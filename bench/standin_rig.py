"""Rehearsal of bench/wheels_up_run.py on Linux, NO REAL NODE: four stand-ins on pseudo-terminals and the fleet program beside them,
started again 5 s after it dies, as systemd does.
    python bench/standin_rig.py <folder> [port]
Lines written to <folder>/ctl act on the rig: auto=1 enable=0 on=1 (the transmitter), unplug=RR, plug=RR, fault=RF.
Drive mode is on at the first start only (--drive); "chat may ask" is switched on its page, by hand."""
import json
import os
import subprocess
import sys
import threading
import time
import tty
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hovernode_fleet.standin import StandIn  # noqa: E402

WHEELS = [("LF", "left", "F"), ("RF", "right", "R"), ("LR", "left", "F"), ("RR", "right", "R")]


class End:
    def __init__(self, sd, folder):
        self.sd, self.link, self.fds = sd, folder / sd.chip.replace(":", "-"), None
        self.link.unlink(missing_ok=True)

    def plug(self):
        master, slave = os.openpty()
        tty.setraw(slave)
        os.set_blocking(master, False)
        self.link.symlink_to(os.ttyname(slave))
        self.fds = (master, slave)

    def unplug(self):
        self.link.unlink(missing_ok=True)
        for fd in self.fds or ():
            os.close(fd)
        self.fds = None

    def step(self, now):
        if self.fds:
            try:
                self.sd.input(os.read(self.fds[0], 1024))
            except OSError:
                pass
        out = self.sd.poll(now)
        if out and self.fds:
            try:
                os.write(self.fds[0], out)
            except OSError:
                pass


def main():
    folder, port = Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else "8090"
    ptys, ctl = folder / "ptys", folder / "ctl"
    ptys.mkdir(parents=True, exist_ok=True)
    ctl.write_text("")
    ends = {p: End(StandIn(f"FF:FF:00:00:00:0{i}", name=f"standin-{p}", machine="skid4", position=p, side=s, fwd_dir=f, script="idle",
                           iface=10, settings={"ibus_auto": "6", "speed_max": "2", "ibus_range": "7"}), ptys)
            for i, (p, s, f) in enumerate(WHEELS, 1)}
    for e in ends.values():
        e.plug()
    (folder / "standins.json").write_text(json.dumps({"pty_dir": str(ptys), "standins": [{"chip": e.sd.chip} for e in ends.values()]}))
    (folder / "drive.json").write_text(json.dumps({"limit_turns_s": 0.5, "chips": [e.sd.chip for e in ends.values()]}))
    cmd = [sys.executable, "-m", "hovernode_fleet", "--no-usb", "--standins", str(folder / "standins.json"), "--port", port, "--drive-config",
           str(folder / "drive.json"), "--event-log", str(folder / "events.jsonl")]
    child = {}

    def keep():
        extra = ["--drive"]
        while True:
            with open(folder / "fleet.log", "a") as log:
                child["p"] = subprocess.Popen(cmd + extra, cwd=ROOT, stdout=log, stderr=log)
            print(time.strftime("%H:%M:%S"), "fleet program", child["p"].pid, *extra, flush=True)
            child["p"].wait()
            extra = []
            time.sleep(5)
    threading.Thread(target=keep, daemon=True).start()
    seen = 0
    try:
        while True:
            lines = ctl.read_text().splitlines()
            for ln in lines[seen:]:
                k, v = ln.split("=")
                print(time.strftime("%H:%M:%S"), ln, flush=True)
                if k in ("plug", "unplug"):
                    getattr(ends[v], k)()
                elif k == "fault":
                    ends[v].sd.fault(1)
                else:
                    for e in ends.values():
                        setattr(e.sd, f"tx_{k}", v == "1")
            seen = len(lines)
            t_end = time.monotonic() + 0.1
            while (now := time.monotonic()) < t_end:
                for e in ends.values():
                    e.step(now)
                time.sleep(0.005)
    finally:
        child["p"].kill()


if __name__ == "__main__":
    main()
