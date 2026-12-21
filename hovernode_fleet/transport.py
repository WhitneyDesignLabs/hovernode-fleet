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

    - Linux (Task 7): the port is opened directly and set raw, echo off, before anything is read, so Linux has
      the shortest possible time to send the node's own text back to it. DTR and RTS are left as Linux sets them
      and never written (lowering them after the open restarts the chip, Task 2: 12 of 12). Whether echo was
      already off at the open (the udev rule deploy/60-hovernode-serial.rules sets it when the port appears) is
      kept in `echo_at_open`.
    - Windows: the contract's rule (NODE-INTERFACE.md section 8): DTR and RTS set low before the open (pyserial).
    """

    def __init__(self, path: str, platform: str | None = None):
        self.path = path
        self.platform = platform or sys.platform
        self.s = None
        self.fd = None
        self.echo_at_open: bool | None = None

    @property
    def describe(self) -> str:
        return f"serial {self.path}"

    def open(self) -> None:
        if not self.platform.startswith("win"):
            self._open_posix()
            return
        import serial  # pyserial
        s = serial.Serial()
        s.port, s.baudrate, s.timeout = self.path, 115200, 0.05
        s.dtr = False
        s.rts = False
        s.open()
        self.s = s

    def _open_posix(self) -> None:
        import termios
        fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            a = termios.tcgetattr(fd)
            self.echo_at_open = bool(a[3] & termios.ECHO)
            set_raw(a)
            termios.tcsetattr(fd, termios.TCSANOW, a)
        except BaseException:
            os.close(fd)
            raise
        self.fd = fd

    def close(self) -> None:
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)
        if self.s is not None:
            try:
                self.s.close()
            finally:
                self.s = None

    def read(self) -> bytes:
        if self.fd is not None:
            import select
            try:
                r, _, _ = select.select([self.fd], [], [], 0.05)
                if not r:
                    return b""
                data = os.read(self.fd, 4096)
            except BlockingIOError:
                return b""
            except OSError as e:
                raise TransportClosed(str(e)) from e
            if not data:     # readable but empty: the device has gone (or a hangup)
                raise TransportClosed("device reports readiness to read but returned no data")
            return data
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
        if self.fd is not None:
            try:
                n = os.write(self.fd, data)
            except BlockingIOError:
                n = 0
            except OSError as e:
                raise TransportClosed(str(e)) from e
            if n != len(data):     # a line is never sent in part: the node would act on the rest as a new line
                raise TransportClosed(f"write took {n} of {len(data)} bytes (output stuck)")
            return
        if self.s is None:
            raise TransportClosed("not open")
        try:
            self.s.write(data)
        except (serial.SerialException, OSError) as e:
            raise TransportClosed(str(e)) from e


def set_raw(a: list) -> None:
    """cfmakeraw plus 115200 8N1, no flow control, reads that never block: on a termios attribute list."""
    import termios
    a[0] &= ~(termios.IGNBRK | termios.BRKINT | termios.PARMRK | termios.ISTRIP | termios.INLCR | termios.IGNCR |
              termios.ICRNL | termios.IXON | termios.IXOFF | termios.IXANY)
    a[1] &= ~termios.OPOST
    a[2] &= ~(termios.CSIZE | termios.PARENB | termios.CSTOPB | getattr(termios, "CRTSCTS", 0))
    a[2] |= termios.CS8 | termios.CREAD | termios.CLOCAL
    a[3] &= ~(termios.ECHO | termios.ECHOE | termios.ECHOK | termios.ECHONL | termios.ICANON | termios.ISIG |
              termios.IEXTEN | getattr(termios, "ECHOCTL", 0) | getattr(termios, "ECHOKE", 0))
    a[4] = a[5] = termios.B115200
    a[6] = list(a[6])
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0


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
