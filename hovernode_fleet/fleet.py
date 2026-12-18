"""The fleet: finds nodes by chip id, attaches and drops them as ports come and go, keeps one record per node."""
from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .node import NodeLink, NodeState
from .transport import SerialTransport, Transport, by_id_path

log = logging.getLogger("hovernode_fleet")

NODE_VID, NODE_PID = 0x303A, 0x1001   # Espressif's own USB serial; the same on every node


@dataclass(frozen=True)
class Found:
    chip: str
    make_transport: Callable[[], Transport]
    standin: bool = False


def scan_usb() -> list[Found]:
    """Every node on USB, keyed by the port's serial number (the chip id). Never by port name."""
    from serial.tools import list_ports
    out = []
    for p in list_ports.comports():
        if p.vid == NODE_VID and p.pid == NODE_PID and p.serial_number:
            chip = p.serial_number.upper()
            path = by_id_path(p.device)
            out.append(Found(chip, (lambda path=path: SerialTransport(path))))
    return out


def load_standins(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def standin_pty_path(cfg: dict, chip: str) -> str:
    return str(Path(cfg.get("pty_dir", "/tmp/hovernode-standins")) / chip.replace(":", "-"))


def scan_standins_pty(cfg: dict) -> list[Found]:
    """Stand-ins served as pseudo-terminals by `python -m hovernode_fleet.standin` (Linux)."""
    out = []
    for s in cfg["standins"]:
        p = standin_pty_path(cfg, s["chip"])
        if Path(p).exists():
            out.append(Found(s["chip"], (lambda p=p: SerialTransport(p)), standin=True))
    return out


class Fleet:
    def __init__(self, scanners: list[Callable[[], list[Found]]], clock=time.monotonic, scan_every=1.0):
        self.scanners = scanners
        self.clock = clock
        self.scan_every = scan_every
        self.nodes: dict[str, NodeState] = {}
        self.links: dict[str, NodeLink] = {}
        self.events: list[tuple[float, str, str]] = []   # (wall time, chip, text); never raw node lines
        self.lock = threading.Lock()
        self._stop = threading.Event()
        self.thread = None

    def event(self, chip: str, text: str):
        with self.lock:
            self.events.append((time.time(), chip, text))
            del self.events[:-200]
        log.info("%s %s", chip, text)

    def scan_once(self):
        found = {}
        for sc in self.scanners:
            try:
                for f in sc():
                    found.setdefault(f.chip, f)
            except Exception as e:  # a scanner failing must not take the others down
                log.warning("scan failed: %s", e)
        # drop links whose thread has ended (port gone or read error)
        for chip, link in list(self.links.items()):
            if not link.alive:
                del self.links[chip]
        for chip, f in found.items():
            if chip in self.links:
                continue
            with self.lock:
                st = self.nodes.get(chip)
                if st is None:
                    st = self.nodes[chip] = NodeState(chip=chip, standin=f.standin)
            link = NodeLink(f.make_transport(), st, clock=self.clock, on_event=self.event)
            try:
                link.open()
            except Exception as e:
                self.event(chip, f"could not open: {e}")
                continue
            self.links[chip] = link
            link.start()
        # a node whose port has gone is kept on the page as disconnected; its link has already closed
        for chip, link in list(self.links.items()):
            if chip not in found:
                link.stop()
                del self.links[chip]

    def start(self):
        self.thread = threading.Thread(target=self._run, name="fleet-scan", daemon=True)
        self.thread.start()

    def _run(self):
        while not self._stop.is_set():
            self.scan_once()
            self._stop.wait(self.scan_every)

    def stop(self):
        self._stop.set()
        if self.thread:
            self.thread.join(timeout=3)
        for link in list(self.links.values()):
            link.stop()

    def snapshot(self) -> list[dict]:
        """A copy of every node's state, for the page. Taken under each link's lock."""
        now = self.clock()
        out = []
        for chip in sorted(self.nodes):
            st = self.nodes[chip]
            link = self.links.get(chip)
            lock = link.lock if link else threading.Lock()
            with lock:
                d = dict(st.__dict__)
                d["by_kind"] = dict(st.by_kind)
                d["recent"] = list(st.recent)
                d["speed"] = st.speed(now)
                d["age"] = st.age(now)
                d["stale"] = st.stale(now) or not st.connected
                d["restarted_recently"] = st.restarted_recently(now)
            out.append(d)
        return out
