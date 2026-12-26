"""Stand-ins for HoverNode wheel nodes, for development. NOT THE FIRMWARE: a toy that speaks the node's lines.

- `StandIn` (node.py): one fake node.
- `InProcessTransport` (below): attach a stand-in to the core in the same process, on any system (tests).
- `python -m hovernode_fleet.standin <config>` (serve.py): serve stand-ins as pseudo-terminals on Linux, so the
  real program opens them like ports.
"""
from __future__ import annotations

import json
import time

from ..transport import Transport, TransportClosed, check_outline
from .node import StandIn


class InProcessTransport(Transport):
    """A Transport whose other end is a StandIn in this process."""

    def __init__(self, standin: StandIn, clock=time.monotonic, wait_s=0.02):
        self.sd = standin
        self.clock = clock
        self.wait_s = wait_s
        self.is_open = False
        self.gone = False             # tests set this to act out an unplug

    @property
    def describe(self) -> str:
        return f"stand-in in process ({self.sd.chip})"

    def open(self):
        self.is_open = True
        self.sd.on_open()

    def close(self):
        self.is_open = False

    def read(self) -> bytes:
        if self.gone or not self.is_open:
            raise TransportClosed("stand-in gone")
        data = self.sd.poll(self.clock())
        if not data and self.wait_s:
            time.sleep(self.wait_s)
        return data

    def write(self, line):
        data = check_outline(line)
        if self.gone or not self.is_open:
            raise TransportClosed("stand-in gone")
        self.sd.input(data)


def from_config(path, clock=time.monotonic) -> list[StandIn]:
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    out = []
    for s in cfg["standins"]:
        out.append(StandIn(s["chip"], name=s.get("name", "node"), machine=s.get("machine", ""),
                           position=s.get("position", ""), side=s.get("side", "left"),
                           fwd_dir=s.get("fwd_dir", "F"), script=s.get("script", "idle"),
                           tear_every=s.get("tear_every", 0), clock=clock,
                           tear_every_s=s.get("tear_every_s", 0), restart_every_s=s.get("restart_every_s", 0),
                           mode=s.get("mode", "ibus"), iface=s.get("iface", 5)))
    return out


__all__ = ["StandIn", "InProcessTransport", "from_config"]
