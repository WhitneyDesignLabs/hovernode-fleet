"""The transport seam: open, close, bytes in, checked lines out.

Everything above this file sees only `Transport` and `LineSplitter`. USB serial is the first implementation;
CAN, later, comes in through the same seam carrying the same logical messages.
"""
from __future__ import annotations

import os
import sys
from abc import ABC, abstractmethod

from .protocol import OutLine


class TransportClosed(Exception):
    """The link went away (unplugged, process gone, read error)."""


class Transport(ABC):
    """One link to one node."""

    @abstractmethod
    def open(self) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def read(self) -> bytes:
        """Whatever has arrived, waiting a short time at most (about 50 ms). b"" if nothing. TransportClosed if gone."""

    @abstractmethod
    def write(self, line: OutLine) -> None:
        """Send one checked line. Only an OutLine is accepted (built by protocol.build_line)."""

    @property
    @abstractmethod
    def describe(self) -> str: ...


def check_outline(line) -> bytes:
    if not isinstance(line, OutLine):
        raise TypeError("a transport sends only an OutLine made by protocol.build_line()")
    return line.data


class LineSplitter:
    """Bytes in, whole lines out. After an open, everything up to the first line end is thrown away: a port
    opened on a running node can begin in the middle of a line (Task 2)."""

    MAX_LINE = 400  # the node cuts its input at 159; its own lines are shorter than this. A longer run is junk.

    def __init__(self):
        self.reset()

    def reset(self):
        self.buf = b""
        self.synced = False
        self.discarded = 0  # bytes thrown away before the first line end, since the last reset
        self.last_data = False

    def sync_on_silence(self):
        """Nothing in the buffer and the line quiet: the next byte starts a line. Call after a quiet spell."""
        if not self.synced and not self.buf:
            self.synced = True

    def feed(self, data: bytes) -> list[str]:
        self.buf += data
        out = []
        while b"\n" in self.buf:
            raw, self.buf = self.buf.split(b"\n", 1)
            if not self.synced:
                self.synced = True
                self.discarded += len(raw) + 1
                continue
            text = raw.decode("utf-8", "replace").rstrip("\r")
            if text:
                out.append(text)
        if data:
            self.last_data = True
        if len(self.buf) > self.MAX_LINE:
            self.discarded += len(self.buf)
            self.buf = b""
            self.synced = False
        return out


# ------------------------------------------------------------------------------------------------ USB serial
class SerialTransport(Transport):
    """A node's own USB port (ESP32-S3 USB serial, 303A:1001), opened by the rule for this operating system.

    - Linux: a plain open; DTR and RTS are left as Linux sets them and never written while the port is open.
      Lowering them after the open restarts the chip (Task 2: 12 of 12); the plain open did not (Tasks 2 and 3).
    - Windows: the contract's rule (NODE-INTERFACE.md section 8): DTR and RTS set low before the open.
    """

    def __init__(self, path: str, platform: str | None = None):
        self.path = path
        self.platform = platform or sys.platform
        self.s = None

    @property
    def describe(self) -> str:
        return f"serial {self.path}"

    def open(self) -> None:
        import serial  # pyserial
        if self.platform.startswith("win"):
            s = serial.Serial()
            s.port, s.baudrate, s.timeout = self.path, 115200, 0.05
            s.dtr = False
            s.rts = False
            s.open()
        else:
            s = serial.Serial(self.path, 115200, timeout=0.05)
        self.s = s

    def close(self) -> None:
        if self.s is not None:
            try:
                self.s.close()
            finally:
                self.s = None

    def read(self) -> bytes:
        import serial
        if self.s is None:
            raise TransportClosed("not open")
        try:
            data = self.s.read(self.s.in_waiting or 1)   # waits up to the 50 ms timeout for the first byte
            if data and self.s.in_waiting:
                data += self.s.read(self.s.in_waiting)
            return data
        except (serial.SerialException, OSError) as e:
            raise TransportClosed(str(e)) from e

    def write(self, line: OutLine) -> None:
        import serial
        data = check_outline(line)
        if self.s is None:
            raise TransportClosed("not open")
        try:
            self.s.write(data)
        except (serial.SerialException, OSError) as e:
            raise TransportClosed(str(e)) from e


def by_id_path(device: str) -> str:
    """On Linux, the /dev/serial/by-id link for a device, if there is one (named by the serial number)."""
    d = "/dev/serial/by-id"
    if os.path.isdir(d):
        real = os.path.realpath(device)
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            if os.path.realpath(p) == real:
                return p
    return device
