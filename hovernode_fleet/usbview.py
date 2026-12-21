"""What the Pi's USB sees, three ways, for the usb_ports tool (Task 7). Reads only; never opens a node's port.

- Linux's view: /sys/bus/usb/devices (what the kernel has enumerated, and which tty it made).
- The hub's own view: a USB GET_STATUS per hub port, the request `lsusb -v` makes. On 21 Dec 11:39 the two
  disagreed for minutes: the hub had LR and RR connected and LF gone, and Linux had heard none of it. Needs write
  access to the hub's device node: deploy/60-hovernode-hub.rules gives it to group dialout. Without it the hub's
  view says so and the rest still works.
- The host controller's complaints since boot (dwc_otg "Timed out waiting for FSM NP transfer"), from the kernel
  log through journalctl (user pi is in group adm).
"""
from __future__ import annotations

import ctypes
import os
import struct
import subprocess
import time

SYS_USB = "/sys/bus/usb/devices"
DEV_USB = "/dev/bus/usb"
TIMEOUT_TEXT = "Timed out waiting for FSM NP transfer"


def _read(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return None


def kernel_view(sys_root: str = SYS_USB) -> dict[str, dict]:
    """Every USB device Linux has enumerated, by port ("1-1.2"): vendor and product ids, names, serial, tty."""
    out = {}
    try:
        names = os.listdir(sys_root)
    except OSError:
        return out
    for name in names:
        if ":" in name or name.startswith("usb"):
            continue                                  # interfaces and root hubs
        d = os.path.join(sys_root, name)
        vid = _read(os.path.join(d, "idVendor"))
        if vid is None:
            continue
        tty = None
        try:
            for sub in sorted(os.listdir(d)):
                if sub.startswith(name + ":"):
                    for t in ("tty",):
                        tp = os.path.join(d, sub, t)
                        if os.path.isdir(tp):
                            ttys = sorted(os.listdir(tp))
                            tty = tty or (ttys[0] if ttys else None)
        except OSError:
            pass
        out[name] = {"vid": vid, "pid": _read(os.path.join(d, "idProduct")),
                     "product": _read(os.path.join(d, "product")),
                     "maker": _read(os.path.join(d, "manufacturer")),
                     "serial": _read(os.path.join(d, "serial")),
                     "busnum": _read(os.path.join(d, "busnum")), "devnum": _read(os.path.join(d, "devnum")),
                     "maxchild": _read(os.path.join(d, "maxchild")), "tty": tty}
    return out


class _Ctrl(ctypes.Structure):
    _fields_ = [("bRequestType", ctypes.c_uint8), ("bRequest", ctypes.c_uint8), ("wValue", ctypes.c_uint16),
                ("wIndex", ctypes.c_uint16), ("wLength", ctypes.c_uint16), ("timeout", ctypes.c_uint32),
                ("data", ctypes.c_void_p)]


USBDEVFS_CONTROL = (3 << 30) | (ctypes.sizeof(_Ctrl) << 16) | (ord("U") << 8) | 0


def hub_view(hub: str, kernel: dict, dev_root: str = DEV_USB) -> dict:
    """The hub's own word on each of its ports: {"ports": {n: {connect, enable, changed}}} or {"error": text}."""
    h = kernel.get(hub)
    if not h or not h.get("busnum") or not h.get("devnum"):
        return {"error": f"Linux does not list hub {hub}"}
    path = os.path.join(dev_root, f"{int(h['busnum']):03d}", f"{int(h['devnum']):03d}")
    try:
        fd = os.open(path, os.O_RDWR)
    except PermissionError:
        return {"error": "no access to the hub (deploy/60-hovernode-hub.rules not installed)"}
    except OSError as e:
        return {"error": f"cannot open the hub: {e.strerror or e}"}
    import fcntl
    ports = {}
    try:
        for n in range(1, int(h.get("maxchild") or 0) + 1):
            buf = ctypes.create_string_buffer(4)
            c = _Ctrl(0xA3, 0x00, 0, n, 4, 1000, ctypes.cast(buf, ctypes.c_void_p))   # GET_STATUS, port n
            try:
                fcntl.ioctl(fd, USBDEVFS_CONTROL, c)
            except OSError as e:
                return {"error": f"the hub did not answer: {e.strerror or e}"}
            status, change = struct.unpack("<HH", buf.raw)
            ports[n] = {"connect": bool(status & 1), "enable": bool(status & 2), "changed": bool(change & 1)}
    finally:
        os.close(fd)
    return {"ports": ports}


def controller_timeouts() -> dict:
    """{"count", "last", "last_minute"} of the host controller's transfer timeouts since boot, or {"error"}."""
    try:
        out = subprocess.run(["journalctl", "-k", "-b", "-o", "short-unix", "--no-pager", "-q", "-g", TIMEOUT_TEXT],
                             capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"error": type(e).__name__}
    if out.returncode not in (0, 1):
        return {"error": (out.stderr.strip().splitlines() or ["journalctl failed"])[-1][:80]}
    times = []
    for ln in out.stdout.splitlines():
        try:
            times.append(float(ln.split(" ", 1)[0]))
        except ValueError:
            pass
    now = time.time()
    return {"count": len(times), "last": times[-1] if times else None,
            "last_minute": sum(1 for t in times if now - t <= 60)}


ENUM_ERRORS = ("error -71", "unable to enumerate", "not accepting address", "device descriptor read")


def enum_errors(window_s: float = 120.0) -> dict:
    """{port: count} of Linux's failures to set up a USB device in the last window_s (protocol errors -71 and
    the like), from the kernel log. {} if none or the log cannot be read."""
    try:
        out = subprocess.run(["journalctl", "-k", "-b", "-o", "short-unix", "--no-pager", "-q",
                              "--since", f"-{int(window_s)}s", "-g", "usb [0-9.-]+: "],
                             capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    counts: dict = {}
    for ln in out.stdout.splitlines():
        if any(e in ln for e in ENUM_ERRORS):
            try:
                port = ln.split(" usb ", 1)[1].split(":", 1)[0]
            except IndexError:
                continue
            counts[port] = counts.get(port, 0) + 1
    return counts


def look(port_names: dict, settle_s: float = 1.5, sleep=time.sleep) -> dict:
    """Everything usb_ports needs. A hub port whose change Linux has not taken is looked at again after
    settle_s: during an ordinary plug-in that lasts a moment; on 21 Dec it lasted until a restart."""
    kernel = kernel_view()
    hubs = sorted({p.rsplit(".", 1)[0] for p in port_names if "." in p})
    hv = {hub: hub_view(hub, kernel) for hub in hubs}
    if any(any(s["changed"] for s in v.get("ports", {}).values()) for v in hv.values()):
        sleep(settle_s)
        kernel = kernel_view()
        hv = {hub: hub_view(hub, kernel) for hub in hubs}
    return {"kernel": kernel, "hubs": hv, "timeouts": controller_timeouts(), "enum_errors": enum_errors()}
