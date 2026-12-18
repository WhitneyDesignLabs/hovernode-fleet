"""One record per node, and the link that keeps it up to date.

NodeState is plain data plus `apply()`, which turns parsed lines into state. NodeLink owns one Transport: it
reads, parses, applies, and asks `id` and `cfg get cpr` at attach and again whenever the node has restarted.
It can send nothing but what protocol.build_line() allows.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from . import protocol
from .protocol import Parser, build_line
from .transport import LineSplitter, Transport, TransportClosed

L_FRESH_S = 1.0          # with no L line for this long, speed comes from the R line's tps=
STALE_S = 3.0            # no line at all for this long: stale
RESTART_MARK_S = 30.0    # how long the "restarted" mark stays up after a restart
ID_RETRY_S = 3.0         # ask again if no reply
SYNC_QUIET_S = 0.3       # after an open, this long with no byte means the next byte starts a line


@dataclass
class NodeState:
    chip: str                                 # the key: the port's USB serial number (the chip's MAC)
    source: str = ""                          # where it is attached, e.g. "serial /dev/serial/by-id/..."
    standin: bool = False                     # a stand-in, not a real node
    connected: bool = False

    # identity, from `id`
    id_chip: str | None = None
    fw: str | None = None
    iface: int | None = None
    name: str | None = None
    machine: str | None = None
    position: str | None = None
    side: str | None = None
    fwd_dir: str | None = None
    id_mode: str | None = None
    id_at: float | None = None
    chip_mismatch: bool = False

    cpr: int | None = None

    # from R lines
    mode: str | None = None
    duty: float | None = None
    cap: float | None = None
    pos: int | None = None
    brake: bool | None = None
    flt: int | None = None
    stop: int | None = None
    stops: int | None = None
    rst: str | None = None
    boot: int | None = None
    ms: int | None = None
    sim: bool | None = None
    out: str | None = None
    r_tps: float | None = None
    r_at: float | None = None

    # from L lines (counts/s on the wire)
    l_loop: str | None = None
    l_tg: float | None = None
    l_v: float | None = None
    l_at: float | None = None

    setup_mode: bool = False                  # the node's Wi-Fi setup mode (seen from its own lines)

    # health
    last_line_at: float | None = None
    attached_at: float | None = None
    restarts: int = 0
    restarted_at: float | None = None
    restart_why: str = ""
    lines: int = 0
    dropped: int = 0                          # started like a known line, did not match it whole
    unknown: int = 0                          # lines of other kinds (counted, not parsed)
    secret: int = 0                           # lines withheld because they may carry the setup password
    by_kind: dict = field(default_factory=dict)
    recent: list = field(default_factory=list)  # (t, text) of the last few lines that matched a safe pattern

    # ------------------------------------------------------------------ derived values
    def machine_factor(self) -> int | None:
        """Wire sign to the machine's sign (contract section 3): -1 if fwd_dir is F, +1 if R."""
        if self.fwd_dir == "F":
            return -1
        if self.fwd_dir == "R":
            return 1
        return None

    def speed(self, now: float) -> dict:
        """Measured and target speed in turns/s, wire sign and machine sign, and where they came from."""
        src, meas, tgt = None, None, None
        if self.l_at is not None and now - self.l_at <= L_FRESH_S and self.cpr:
            meas, tgt, src = self.l_v / self.cpr, self.l_tg / self.cpr, "L"
        elif self.r_tps is not None:
            meas, src = self.r_tps, "R"
        f = self.machine_factor()
        return {
            "source": src,
            "wire": meas, "target_wire": tgt,
            "machine": None if meas is None or f is None else meas * f,
            "target_machine": None if tgt is None or f is None else tgt * f,
        }

    def age(self, now: float) -> float | None:
        return None if self.last_line_at is None else now - self.last_line_at

    def stale(self, now: float) -> bool:
        a = self.age(now)
        if a is None:
            return self.attached_at is not None and now - self.attached_at > STALE_S
        return a > STALE_S

    def restarted_recently(self, now: float) -> bool:
        return self.restarted_at is not None and now - self.restarted_at <= RESTART_MARK_S

    # ------------------------------------------------------------------ applying lines
    def apply(self, p: protocol.Parsed, now: float) -> str | None:
        """Update from one parsed line. Returns "restart" when this line shows the node restarted."""
        self.lines += 1
        self.last_line_at = now
        self.by_kind[p.first or p.kind] = self.by_kind.get(p.first or p.kind, 0) + 1
        if p.kind == "torn":
            self.dropped += 1
            return None
        if p.kind == "secret":
            self.secret += 1
            if p.fields and p.fields.get("setup"):
                self.setup_mode = True
            return None
        if p.kind == "other":
            self.unknown += 1
            if p.fields and p.fields.get("setup") is False:
                self.setup_mode = False
            return None
        if p.text is not None:
            self.recent.append((now, p.text))
            del self.recent[:-8]
        f = p.fields
        event = None
        if p.kind == "R":
            boot, ms = int(f["boot"]), int(f["ms"])
            if self.boot is not None and boot > self.boot:
                event = f"boot {self.boot} -> {boot}"
            elif self.boot is not None and boot == self.boot and self.ms is not None and ms < self.ms:
                event = f"ms went back ({self.ms} -> {ms})"
            elif self.boot is not None and boot < self.boot:
                event = f"boot {self.boot} -> {boot} (power cycled?)"
            self.boot, self.ms = boot, ms
            self.duty, self.cap = float(f["duty"]), float(f["cap"])
            self.pos = int(f["pos"])
            self.brake = f["brk"] == "1"
            self.flt, self.stop, self.stops = int(f["flt"]), int(f["stop"]), int(f["stops"])
            self.rst, self.mode, self.sim, self.out = f["rst"], f["mode"], f["sim"] == "1", f["out"]
            self.r_tps, self.r_at = float(f["tps"]), now
        elif p.kind == "L":
            self.l_loop, self.l_tg, self.l_v, self.l_at = f["loop"], float(f["tg"]), float(f["v"]), now
            if self.boot is not None and self.ms is not None and int(f["ms"]) < self.ms - 1000:
                event = f"ms went back ({self.ms} -> {f['ms']})"
                self.ms = int(f["ms"])
        elif p.kind == "boot":
            event = f"boot line (boot {f['boot']}, reset {f['reset']})"
            self.boot, self.ms = int(f["boot"]), 0
        elif p.kind == "id":
            self.id_chip, self.fw, self.iface = f["chip"], f["fw"], int(f["iface"])
            self.name, self.machine, self.position = f["name"], f["machine"], f["position"]
            self.side, self.fwd_dir, self.id_mode = f["side"], f["fwd_dir"], f["mode"]
            self.id_at = now
            self.chip_mismatch = f["chip"] != self.chip
        elif p.kind == "cfg":
            k, v = f["key"], f["value"]
            if k == "cpr" and v.isdigit() and 100 <= int(v) <= 2000:
                self.cpr = int(v)
            elif k in ("name", "machine", "position") and not f.get("set"):
                setattr(self, k, v)
        if event:
            self.restarts += 1
            self.restarted_at = now
            self.restart_why = event
            # the speed record from before the restart no longer holds
            self.l_at = None
            return "restart"
        return None


class NodeLink:
    """Keeps one NodeState up to date from one Transport. Thread-safe snapshots through `lock`."""

    def __init__(self, transport: Transport, state: NodeState, clock=time.monotonic, on_event=None):
        self.t = transport
        self.state = state
        self.clock = clock
        self.lock = threading.Lock()
        self.parser = Parser()
        self.splitter = LineSplitter()
        self.on_event = on_event or (lambda node, text: None)
        self.want_id = True          # ask id and cpr at attach and after every restart
        self.asked_at = None
        self.sent = []               # (t, text) of every line sent, for tests and the record
        self._stop = threading.Event()
        self.thread = None

    # -------------------------------------------------------------- one step, used by the thread and by tests
    def open(self):
        self.t.open()
        self.splitter.reset()
        self.opened_at = self.last_data_at = self.clock()
        with self.lock:
            self.state.connected = True
            self.state.attached_at = self.clock()
            self.state.source = self.t.describe
        self.on_event(self.state.chip, f"attached ({self.t.describe})")

    def close(self):
        try:
            self.t.close()
        finally:
            with self.lock:
                self.state.connected = False
            self.on_event(self.state.chip, "detached")

    def send(self, cmd: str):
        line = build_line(cmd)           # refuses anything not on the closed list
        self.t.write(line)
        self.sent.append((self.clock(), line.text))

    def service(self) -> None:
        """Read what has arrived, apply it, and ask for identity when needed. Raises TransportClosed."""
        data = self.t.read()
        now = self.clock()
        if data:
            self.last_data_at = now
        elif not self.splitter.synced and now - max(self.opened_at, self.last_data_at) >= SYNC_QUIET_S:
            self.splitter.sync_on_silence()
        if data:
            for text in self.splitter.feed(data):
                p = self.parser.parse(text)
                with self.lock:
                    ev = self.state.apply(p, now)
                if ev == "restart":
                    self.want_id = True
                    self.asked_at = None
                    self.on_event(self.state.chip, f"RESTART: {self.state.restart_why}")
                if p.kind == "torn":
                    self.on_event(self.state.chip, f"dropped a torn {p.torn_kind} line")
        # Ask only once the reader is at a line start, or the reply could be thrown away as a partial first line.
        need = self.want_id and self.splitter.synced and (self.asked_at is None or now - self.asked_at >= ID_RETRY_S)
        if need:
            self.asked_at = now
            self.send("id")
            self.send("cfg get cpr")
        with self.lock:
            st = self.state
            if self.want_id and st.id_at is not None and (self.asked_at is None or st.id_at >= self.asked_at) \
                    and st.cpr is not None:
                self.want_id = False

    # -------------------------------------------------------------- thread
    def start(self):
        self.thread = threading.Thread(target=self._run, name=f"node-{self.state.chip}", daemon=True)
        self.thread.start()

    def _run(self):
        try:
            while not self._stop.is_set():
                self.service()
        except TransportClosed as e:
            self.on_event(self.state.chip, f"link lost: {e}")
        except Exception as e:  # keep the program up; the scan will reattach
            self.on_event(self.state.chip, f"link error: {type(e).__name__}: {e}")
        finally:
            try:
                self.close()
            except Exception:
                pass

    def stop(self):
        self._stop.set()
        if self.thread:
            self.thread.join(timeout=2)

    @property
    def alive(self) -> bool:
        return self.thread is not None and self.thread.is_alive()
