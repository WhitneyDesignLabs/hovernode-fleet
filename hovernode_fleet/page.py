"""The page: every node laid out like its machine, front at the top, updated ten times a second.

Per node: speed and target, who is commanding, the radio link in the contract's sense, the drive state, the last
stop with its age, the stops kept in the chip (firmware v2.14a), the node's last `#` line, its recent events, and (unless --read-only) Identify, the three text
settings and a Save that asks first. Per machine: one transmitter panel from the nodes' C lines, a recorder (it only
listens), and a red banner when a wheel shows a latched fault or is pushed but shows no counts (deadwheel.py).
At the top the drive mode switch: off at every start; only with it on can this program move a wheel. Then a chip on config/drive.json also has a "Brain drive" panel (Task 9); the page that presses Start must
keep being heard from (BEAT_JS), or the drive stops. A machine whose geometry is known has a "Moves" panel instead (Task
12): a bounded straight or pivot of all its wheels, a route of up to ten of them, and the switch that lets chat ask.
Plain and readable from across a bench. NiceGUI.
"""
from __future__ import annotations

import html
import logging
import time

from nicegui import Client, run, ui

from . import pilot, pipower, sonar, transmitter
from .drive import DriveRefused
from .fleet import Fleet
from .layout import Layout, place
from .moves import STEER, WAY, closed_words, did_words, obstacle_words, route_end_words, so_far_words, step_words, wheel_words
from .protocol import IFACE_WORDS, RefusedLine, fault_words, text_problem
from .recorder import RecordError, hms, size_words
from .words import (FROZEN_MARK, ago, clock, counters, facts, fault_mark, fmt, frozen_stops, hang_mark, label, own_stop_lines, start_mark,
                    stop_list_head, stop_list_lines)

log = logging.getLogger("hovernode_fleet")

PX_PER_TURN = 90         # how far the tread stripes move per wheel turn
UPDATE_S = 0.1
EVENTS_ON_CARD = 4
RECORDINGS_SHOWN = 12

# The dead-man: the browser itself says "still here" five times a second while its tab can be seen. A closed tab, a
# hidden tab, a sleeping laptop or a cut network all fall silent, and the drive this page started stops within 1 s.
BEAT_JS = """<script>setInterval(() => {
  if (document.visibilityState === "visible" && window.emitEvent) { try { emitEvent("hn_beat"); } catch (e) {} }
}, 200);</script>"""

CSS = """
body { background:#f4f4f2; }
.hn-title { font-size:1.4rem; font-weight:700; }
.hn-front { font-size:.85rem; letter-spacing:.15em; color:#555; text-align:center; }
.hn-machine { display:grid; gap:12px; }
.hn-card { background:#fff; border:2px solid #ccc; border-radius:10px; padding:10px; min-width:0; }
.hn-card.stale { border-color:#c62828; background:#fff4f4; }
.hn-card.restarted { border-color:#ef6c00; }
.hn-head { display:flex; flex-wrap:wrap; align-items:baseline; gap:6px; }
.hn-name { font-size:1.15rem; font-weight:700; }
.hn-pos { font-size:1.3rem; font-weight:800; }
.hn-chip { font-family:monospace; color:#555; }
.hn-port { font-size:.8rem; color:#555; } .hn-port small { font-family:monospace; color:#888; }
.hn-badge { font-size:.75rem; font-weight:700; padding:1px 6px; border-radius:4px; color:#fff; }
.b-stale { background:#c62828; } .b-restart { background:#ef6c00; } .b-sim { background:#6a1b9a; }
.b-standin { background:#455a64; } .b-setup { background:#ad1457; } .b-mismatch { background:#000; } .b-port { background:#6d4c41; }
.b-unsaved { background:#f9a825; color:#000; } .b-unlocked { background:#b71c1c; } .b-iface { background:#000; }
.hn-body { display:flex; gap:12px; align-items:center; margin-top:6px; }
.hn-tread { width:44px; height:110px; border:3px solid #222; border-radius:8px; flex:none;
  background-image: repeating-linear-gradient(0deg, #333 0 10px, #9e9e9e 10px 22px); }
.hn-dir { font-size:1.4rem; font-weight:800; width:5.5rem; text-align:center; flex:none; white-space:nowrap; }
.hn-speed { font-size:2.0rem; font-weight:800; font-variant-numeric:tabular-nums; line-height:1.1; }
.hn-unit { font-size:.9rem; font-weight:400; color:#555; }
.hn-target { font-size:1.05rem; font-variant-numeric:tabular-nums; color:#333; }
.hn-facts { display:grid; grid-template-columns:auto 1fr; gap:1px 8px; margin-top:6px; font-size:.95rem; }
.hn-k { color:#666; } .hn-v { font-weight:600; overflow-wrap:anywhere; }
.hn-v.bad { color:#c62828; } .hn-v.who { color:#0d47a1; }
.hn-hash { font-family:monospace; font-size:.8rem; color:#333; background:#f2f2f2; padding:2px 4px; margin-top:4px;
  overflow-wrap:anywhere; }
.hn-events { font-size:.8rem; color:#333; margin-top:4px; font-variant-numeric:tabular-nums; }
.hn-events div { overflow-wrap:anywhere; }
.hn-small { font-size:.8rem; color:#666; margin-top:4px; font-variant-numeric:tabular-nums; }
.hn-tx { background:#fff; border:2px solid #90a4ae; border-radius:10px; padding:8px 10px; font-size:.95rem; }
.hn-tx .tiles { display:flex; flex-wrap:wrap; gap:8px; margin:6px 0; }
.hn-tx .tile { border:1px solid #cfd8dc; border-radius:6px; padding:3px 8px; min-width:7.5rem; }
.hn-tx .tile .k { font-size:.8rem; color:#555; } .hn-tx .tile .v { font-size:1.2rem; font-weight:800;
  font-variant-numeric:tabular-nums; }
.hn-tx .bad { color:#c62828; font-weight:700; } .hn-tx .dim { color:#888; font-size:.8rem; }
.hn-drive { border:3px solid #1565c0; border-radius:8px; padding:8px; margin-top:8px; background:#f3f8ff; }
.hn-drive.on { border-color:#c62828; background:#fff3e0; }
.hn-drive .t { font-weight:800; font-size:1.05rem; } .hn-drive .who { font-weight:700; }
.hn-drive .num { font-size:1.15rem; font-weight:700; font-variant-numeric:tabular-nums; }
.hn-drive .law { font-size:.9rem; font-weight:700; color:#c62828; }
.hn-dead { background:#c62828; color:#fff; font-weight:800; font-size:1.15rem; border-radius:8px; padding:8px 12px; }
.hn-dead div { overflow-wrap:anywhere; }
.hn-start { background:#ffe0b2; border:2px solid #ef6c00; font-weight:600; border-radius:8px; padding:6px 12px; }
.hn-own { background:#fff8e1; border:2px solid #ffb300; border-radius:8px; padding:6px 12px; font-size:.95rem;
  font-variant-numeric:tabular-nums; } .hn-own div:first-child { font-weight:700; }
.hn-mode { border:3px solid #78909c; border-radius:8px; padding:6px 12px; background:#fff; }
.hn-mode.on { border-color:#c62828; background:#fff3e0; } .hn-mode .t { font-weight:800; font-size:1.1rem; }
.hn-card.dead { border:4px solid #c62828; }
.hn-rec { background:#fff; border:2px solid #90a4ae; border-radius:10px; padding:8px 10px; }
.hn-rec.on { border-color:#c62828; } .hn-rec table { font-size:.9rem; font-variant-numeric:tabular-nums; }
.hn-rec td { padding:1px 12px 1px 0; } .hn-rec a { color:#0d47a1; text-decoration:underline; }
.b-dead, .b-hang { background:#c62828; font-size:.95rem !important; }
.b-frozen { background:#8d6e00; }
.b-handover { background:#d50000; font-size:.95rem !important; }
.hn-moves table { font-size:.9rem; font-variant-numeric:tabular-nums; } .hn-moves td { padding:2px 12px 2px 0; vertical-align:top; }
.hn-moves .big { font-size:1.5rem; font-weight:800; font-variant-numeric:tabular-nums; }
.hn-moves .chaton { background:#ffcc80; border-radius:6px; padding:2px 8px; font-weight:700; }
.hn-sonar { background:#fff; border:2px solid #90a4ae; border-radius:10px; padding:8px 10px; }
.hn-sonar .grid { display:grid; grid-template-columns:max-content repeat(3, minmax(0, 8rem)); gap:6px; align-items:center; margin:6px 0; }
.hn-sonar .tile { border:1px solid #cfd8dc; border-radius:6px; padding:3px 8px; font-size:1.2rem; font-weight:800; text-align:center;
  font-variant-numeric:tabular-nums; } .hn-sonar .tile.none { color:#888; font-weight:400; font-size:1rem; }
.hn-sonar .tile.bad { color:#c62828; border-color:#c62828; font-size:1rem; }
.hn-sonar .fake { background:#455a64; color:#fff; font-weight:700; border-radius:4px; padding:1px 8px; }
.hn-foot { font-size:.85rem; color:#555; }
@media (max-width: 640px) { .hn-speed { font-size:1.6rem; } .hn-tread { height:80px; width:36px; } }
"""


class ModePanel:
    """The drive mode switch of the whole program, for Scott. Every rule is in Fleet.drive_mode; this only asks."""

    def __init__(self, fleet: Fleet):
        self.fleet, self.last, self.n = fleet, None, 0
        with ui.element("div").classes("hn-mode w-full") as self.box:
            with ui.row().classes("items-center gap-3"):
                self.switch = ui.switch("Drive mode", value=fleet.drive_on, on_change=lambda e: self.ask(e.value)).classes("t")
                self.text = ui.label("").classes("font-bold")
            self.why = ui.label("").classes("hn-small")
            ui.label("Off at every start of this program and of the Pi. It goes on only with every wheel at rest and the handover "
                     "switch off, and off at any time: that also stops a running move.").classes("hn-small")

    def ask(self, on: bool):
        if on == self.fleet.drive_on:
            return
        try:
            self.fleet.drive_mode(on)
        except DriveRefused as e:
            ui.notify(f"Drive mode stays off: {e}", type="warning", multi_line=True)
            self.switch.set_value(False)

    def update(self):
        on = self.fleet.drive_on
        if self.switch.value != on:
            self.switch.set_value(on)
        self.n += 1
        if self.last is not None and self.last[0] == on and self.n % 5:       # twice a second is enough for the reason
            return
        why = None if on else self.fleet.drive_mode_refusal()
        if self.last != (on, why):
            self.last = (on, why)
            self.box.classes(replace="hn-mode w-full on" if on else "hn-mode w-full")
            self.text.set_text("ON: the Pi may move this robot while the transmitter's enable and handover are on" if on else
                               "off: the Pi can not move a wheel")
            self.why.set_text("" if on else f"It can not be turned on now: {why}" if why else "It can be turned on now.")


class DrivePanel:
    """Brain drive on one node's card. It only asks: every rule is in the core (drive.blocked), which checks again
    before each speed it sends. The target is taken at Start; to change it, stop first."""

    def __init__(self, chip: str, fleet: Fleet, page: str):
        self.chip, self.fleet, self.page = chip, fleet, page
        self.last = {}
        lim = fleet.drive_limit(chip)
        with ui.element("div").classes("hn-drive") as self.box:
            ui.label(f"Brain drive (limit {lim:.2f} turns/s)").classes("t")
            self.who = ui.label("").classes("who")
            with ui.row().classes("w-full items-center gap-3 no-wrap"):
                self.slider = ui.slider(min=-lim, max=lim, step=0.01, value=0).classes("grow")
                self.box_n = ui.number(label="target, turns/s", value=0, min=-lim, max=lim, step=0.05,
                                       format="%.2f").classes("w-32")
                self.slider.bind_value(self.box_n)
            ui.label("+ is forward for the machine, as this card shows speed").classes("hn-small")
            with ui.row().classes("w-full gap-3"):
                self.go = ui.button("Start", on_click=self.start).props("no-caps color=green-8")
                ui.button("STOP", on_click=self.stop).props("no-caps color=red-9 size=xl").classes("grow")
            self.why = ui.label("").classes("hn-small")
            self.nums = ui.label("").classes("num")
            ui.label(f"One Start drives for {fleet.drive_config.seconds:g} s at most, then the program stops the wheel."
                     ).classes("hn-small")
            ui.label("The transmitter always wins: enable switch off, or the handover switch off, stops the Pi."
                     ).classes("law")

    def start(self):
        try:
            self.fleet.drive_start(self.chip, self.box_n.value, self.page)
        except (DriveRefused, RefusedLine, LookupError, PermissionError) as e:
            ui.notify(f"Not started: {e}", type="warning", multi_line=True)

    def stop(self):
        try:
            self.fleet.drive_stop(self.chip, "Stop on the page")
        except (DriveRefused, LookupError, PermissionError) as e:
            ui.notify(f"STOP NOT SENT: {e}. Use the transmitter's enable switch.", type="negative", multi_line=True)

    def _set(self, el, text):
        if self.last.get(id(el)) != text:
            self.last[id(el)] = text
            el.set_text(text)

    def update(self, n: dict):
        d = n.get("drive")
        if not d:
            return
        on = d["target"] is not None
        if self.last.get("on") is True and not on:
            self.slider.set_value(0)                    # after any stop the next Start needs a target again
        if self.last.get("on") != on:
            self.last["on"] = on
            self.box.classes(replace="hn-drive on" if on else "hn-drive")
            self.slider.set_enabled(not on)
            self.box_n.set_enabled(not on)
        who = ("the Pi (handover switch on)" if n.get("src") == "usb" else
               "the radio sticks" if n.get("mode") == "ibus" else f"nobody here: mode {n.get('mode') or '-'}")
        self._set(self.who, f"Who has the wheel now: {who}" if not n["stale"] else "Who has the wheel now: not known")
        ready = not on and d["blocked"] is None
        if self.last.get("ready") != ready:
            self.last["ready"] = ready
            self.go.set_enabled(ready)
        mine = "this page" if d["owner"] == self.page else "another page"
        self._set(self.why, f"DRIVING at {d['target']:+.2f} turns/s, started from {mine}. "
                  f"Stops by itself in {d['left']:.0f} s" if on else
                  ("Ready: set a target, then Start" if ready else f"Start is off: {d['blocked']}"))
        sp = n["speed"]
        self._set(self.nums, f"node's speed {fmt(sp['machine'])} · node's target {fmt(sp['target_machine'])} turns/s")


class NodeCard:
    FACTS = ("mode", "commanding", "radio", "drive", "node says", "duty", "brake", "fault", "last stop", "boot", "speed limit",
             "frozen stop")

    def __init__(self, chip: str, fleet: Fleet, page: str = ""):
        self.chip = chip
        self.fleet = fleet
        self.offset = 0.0
        self.last = {}
        self.n = {}
        with ui.element("div").classes("hn-card") as self.card:
            with ui.element("div").classes("hn-head"):
                self.pos = ui.label("").classes("hn-pos")
                self.name = ui.label("").classes("hn-name")
                self.chiplabel = ui.label("").classes("hn-chip")
                self.portlabel = ui.html("", sanitize=False).classes("hn-port")
                self.badges = ui.element("div").classes("hn-head")
            with ui.element("div").classes("hn-body"):
                self.tread = ui.element("div").classes("hn-tread")
                self.dir = ui.label("").classes("hn-dir")
                with ui.element("div"):
                    self.speed = ui.html("", sanitize=False).classes("hn-speed")
                    self.target = ui.label("").classes("hn-target")
            with ui.element("div").classes("hn-facts"):
                self.facts = {}
                for k in self.FACTS:
                    ui.label(k).classes("hn-k")
                    self.facts[k] = ui.label("").classes("hn-v")
            alone = fleet.drive_limit(chip) is not None and not fleet.has_moves(chip)
            self.drive = DrivePanel(chip, fleet, page) if alone else None
            self.hashline = ui.label("").classes("hn-hash")
            self.reply = ui.label("").classes("hn-small")
            self.events = ui.html("", sanitize=False).classes("hn-events")
            with ui.expansion("all events (last 50)").classes("w-full text-sm"):
                self.allevents = ui.html("", sanitize=False).classes("hn-events")
            with ui.expansion("stops kept in the chip").classes("w-full text-sm") as self.stopbox:
                self.stoplist = ui.html("", sanitize=False).classes("hn-events")
            self.small = ui.label("").classes("hn-small")
            with ui.row().classes("gap-2 mt-1"):
                self.clear_dead = ui.button("Clear the wheel mark", on_click=lambda: fleet.clear_mark(chip, "dead")).props(
                    "dense no-caps color=red-9")
                self.clear_hang = ui.button("Clear the hang mark", on_click=lambda: fleet.clear_mark(chip, "hang")).props(
                    "dense no-caps outline color=red-9")
            self.clear_dead.set_visibility(False)
            self.clear_hang.set_visibility(False)
            if not fleet.read_only:
                with ui.row().classes("gap-2 mt-1"):
                    ui.button("Identify", on_click=self.identify).props("dense no-caps outline")
                    ui.button("Name, machine, position…", on_click=self.edit).props("dense no-caps outline")
                    ui.button("Mode…", on_click=self.mode_ask).props("dense no-caps outline")
                    ui.button("Save…", on_click=self.save_ask).props("dense no-caps outline color=orange-9")

    # ---------------------------------------------------------------- configure (not with --read-only)
    def _try(self, what, fn) -> bool:
        try:
            fn()
            return True
        except RefusedLine as e:
            ui.notify(f"{what}: refused here, not sent: {e}", type="negative", multi_line=True)
        except (LookupError, PermissionError) as e:
            ui.notify(f"{what}: {e}", type="warning")
        return False

    def identify(self):
        if self._try("Identify", lambda: self.fleet.identify(self.chip)):
            ui.notify("Identify sent: the node's LED flashes white for 10 s", type="info")

    def edit(self):
        n = self.n
        with ui.dialog() as dlg, ui.card().classes("min-w-[22rem]"):
            ui.label(f"Node {n['chip']}").classes("font-bold")
            ui.label("Changes are in use at once and kept only after Save.").classes("text-sm text-gray-600")
            fields = {}
            for key in ("name", "machine", "position"):
                fields[key] = ui.input(key, value=n.get(key) or "",
                                       validation=lambda v, key=key: text_problem(key, v)).classes("w-full")

            def send():
                changed = [(k, f.value) for k, f in fields.items() if f.value != (n.get(k) or "")]
                for k, v in changed:
                    why = text_problem(k, v)
                    if why:
                        ui.notify(f"{k}: {why}: nothing sent", type="negative")
                        return
                for k, v in changed:
                    self._try(f"set {k}", lambda k=k, v=v: self.fleet.set_text(self.chip, k, v))
                dlg.close()

            with ui.row():
                ui.button("Send", on_click=send).props("no-caps")
                ui.button("Cancel", on_click=dlg.close).props("no-caps flat")
        dlg.open()

    def mode_ask(self):
        n = self.n
        now = n.get("mode")
        new = "serial" if now == "ibus" else "ibus"
        with ui.dialog() as dlg, ui.card().classes("max-w-[28rem]"):
            ui.label(f"{label(n)} ({n['chip'][-5:]}): change mode {now or '-'} to {new}?").classes("font-bold")
            ui.label("Enable off and handover off first.").classes("font-bold text-red-8")
            ui.label("In mode ibus the transmitter drives this wheel as soon as the enable switch is on and the sticks "
                     "have been at neutral." if new == "ibus" else
                     "In mode serial the transmitter no longer drives or stops this wheel.").classes("text-sm")
            ui.label("Only on a stopped node. In use at once, not saved: a restart brings the old mode back unless you "
                     "use Save.").classes("text-sm")

            def go():
                self._try("Mode", lambda: self.fleet.set_mode(self.chip, new))
                dlg.close()

            with ui.row():
                ui.button(f"Yes, change to {new}", on_click=go).props("no-caps color=orange-9")
                ui.button("Cancel", on_click=dlg.close).props("no-caps flat")
        dlg.open()

    def save_ask(self):
        n = self.n
        with ui.dialog() as dlg, ui.card().classes("max-w-[28rem]"):
            ui.label(f"Save {n.get('position') or ''} {n.get('name') or ''} ({n['chip'][-5:]}) to its flash?").classes(
                "font-bold")
            ui.label("This writes every setting the node has in use to its flash, so a restart keeps them. "
                     "The node refuses while its wheel is driven.").classes("text-sm")
            if not n.get("unsaved"):
                ui.label("Nothing was changed from this page since the last save or restart.").classes(
                    "text-sm text-gray-600")

            def go():
                self._try("Save", lambda: self.fleet.save(self.chip))
                dlg.close()

            with ui.row():
                ui.button("Yes, save to flash", on_click=go).props("no-caps color=orange-9")
                ui.button("Cancel", on_click=dlg.close).props("no-caps flat")
        dlg.open()

    # ---------------------------------------------------------------- updating
    def _set(self, key, el, text):
        if self.last.get(key) != text:
            self.last[key] = text
            if isinstance(el, ui.html):
                el.set_content(text)
            else:
                el.set_text(text)

    def _cls(self, key, el, cls):
        if self.last.get("cls:" + key) != cls:
            self.last["cls:" + key] = cls
            el.classes(replace=cls)

    def update(self, n: dict, dt: float, wall: float):
        self.n = n
        sp = n["speed"]
        m = sp["machine"]
        self._set("pos", self.pos, n.get("position") or "")
        self._set("name", self.name, n.get("name") or "(no id yet)")
        self._set("chip", self.chiplabel, n["chip"].replace(":", "")[-4:])
        self._set("port", self.portlabel, port_html(n))

        if self.drive:
            self.drive.update(n)

        badges = []
        for key, on, btn in (("m_dead", bool(n.get("dead")), self.clear_dead), ("m_hang", bool(n.get("hang_at")),
                                                                                self.clear_hang)):
            if self.last.get(key, False) != on:
                self.last[key] = on
                btn.set_visibility(on)
        if n.get("flt"):
            badges.append((f"FAULT {n['flt']}: {fault_words(n['flt']).upper()}", "b-dead"))
        if n.get("dead"):
            badges.append((n["dead"]["text"], "b-dead"))
        if n.get("hang_at"):
            badges.append((f"{hang_mark(n)} ({n['hang_text']})", "b-hang"))
        if n.get("handover_at_attach"):
            badges.append(("HANDOVER SWITCH WAS ON AT PLUG-IN: SWITCH IT OFF", "b-handover"))
        if not n["connected"] and n.get("attach_error"):
            badges.append((f"NOT ATTACHED: {n['attach_error']} (try {n.get('attach_tries', 0)})", "b-stale"))
        elif not n["connected"]:
            badges.append(("DISCONNECTED", "b-stale"))
        elif n["stale"]:
            badges.append((f"STALE {n['age']:.0f} s" if n["age"] is not None else "STALE", "b-stale"))
        if n["iface_ok"] is False:
            badges.append((f"INTERFACE {n['iface']}, NOT SUPPORTED (this program speaks {IFACE_WORDS})", "b-iface"))
        if n["restarted_recently"]:
            badges.append((f"RESTARTED ({n['restart_why']})", "b-restart"))
        if n["standin"]:
            badges.append(("STAND-IN", "b-standin"))
        if n["sim"]:
            badges.append(("SIMULATED WHEEL", "b-sim"))
        if n["setup_mode"]:
            badges.append(("SETUP MODE", "b-setup"))
        if n["chip_mismatch"]:
            badges.append(("CHIP ID MISMATCH", "b-mismatch"))
        if n["unsaved"]:
            badges.append(("CHANGED, NOT SAVED", "b-unsaved"))
        if n.get("port_mismatch"):
            badges.append((f"IN THE {n['port_name']} PORT", "b-port"))
        if frozen_stops(n):
            badges.append((FROZEN_MARK, "b-frozen"))
        if n.get("unlock"):
            badges.append(("SPEED UNLOCKED", "b-unlocked"))
        key = tuple(badges)
        if self.last.get("badges") != key:
            self.last["badges"] = key
            self.badges.clear()
            with self.badges:
                for text, cls in badges:
                    ui.label(text).classes(f"hn-badge {cls}")
        self._cls("card", self.card, "hn-card" + (" stale" if n["stale"] else "") +
                  (" restarted" if n["restarted_recently"] else "") + (" dead" if n.get("dead") or n.get("flt") else ""))

        # The tread is seen from above: its stripes move the way the machine goes (up the page = forward).
        if m is not None and not n["stale"]:
            self.offset = (self.offset - m * PX_PER_TURN * dt) % 22
        self.tread.style(f"background-position-y:{self.offset:.1f}px")
        if m is None:
            d = "?"
        elif abs(m) < 0.02:
            d = "still"
        else:
            d = "▲ FWD" if m > 0 else "▼ BACK"
        self._set("dir", self.dir, d)
        src = sp["source"]
        self._set("speed", self.speed,
                  f"{fmt(m)} <span class='hn-unit'>turns/s{'' if src != 'R' else ' (avg)'}</span>")
        tm = sp["target_machine"]
        self._set("target", self.target, f"target {fmt(tm)}" if tm is not None else "target -")

        for k, (text, bad) in facts(n, wall).items():
            self._set(k, self.facts[k], text)
            if k in ("radio", "fault", "node says"):
                self._cls(k, self.facts[k], "hn-v" + (" bad" if bad else ""))
            elif k == "commanding":
                self._cls(k, self.facts[k], "hn-v who")
        lp = n.get("last_plain")
        self._set("hash", self.hashline, f"{lp[1]}   ({ago(wall - lp[0])})" if lp else "(no # line yet)")
        lr = n.get("last_reply")
        self._set("reply", self.reply, f"last reply: {lr[1]}  ({ago(wall - lr[0])})" if lr else "")
        evs = n.get("events") or []
        sig = (len(evs), evs[-1][0] if evs else None)
        if self.last.get("evsig") != sig:
            self.last["evsig"] = sig
            rows = [f"<div>{clock(t)} {html.escape(text)}</div>" for t, text in reversed(evs)]
            self.events.set_content("".join(rows[:EVENTS_ON_CARD]) or "<div>(no events yet)</div>")
            self.allevents.set_content("".join(rows) or "<div>(none)</div>")
        sig = (n.get("iface"), n.get("stop_list_at"), n.get("fwd_dir"))
        if self.last.get("slsig") != sig:
            self.last["slsig"] = sig
            self.stopbox.set_text(stop_list_head(n))
            self.stoplist.set_content("".join(f"<div>{html.escape(ln)}</div>" for ln in stop_list_lines(n)))
        self._set("small", self.small, counters(n))


USUAL = {"straight": 0.2, "pivot": 0.5}      # turns/s the page starts with. A pivot: about the middle of what Scott's own turns use


class MovesPanel:
    """Bounded moves of one machine. It only asks, as chat does: every rule is in moves.py, which checks again."""

    def __init__(self, machine: str, fleet: Fleet, page: str):
        self.machine, self.moves, self.page, self.last = machine, fleet.all_moves, page, {}
        lim = fleet.all_moves.limits
        with ui.element("div").classes("hn-drive hn-moves w-full") as self.box:
            ui.label("Moves: all four wheels together, a bounded distance or angle").classes("t")
            # The text that comes and goes is below the buttons: STOP must not shift when a move starts.
            with ui.row().classes("w-full items-stretch gap-4"):
                with ui.column().classes("grow gap-1"):
                    self.fields, self.gos = {}, []
                    for kind, what, step, value, big in (("straight", "distance, m (+ forward)", 0.1, 0.3, lim.distance_m),
                                                         ("pivot", "angle, degrees (+ left)", 5, 90, lim.angle_deg)):
                        with ui.row().classes("items-center gap-3"):
                            ui.label(kind.capitalize()).classes("font-bold w-16")
                            a = ui.number(label=what, value=value, min=-big, max=big, step=step).classes("w-44")
                            v = ui.number(label="speed, turns/s", value=USUAL[kind], min=0, max=lim.top_speed(kind), step=0.05,
                                          format="%.2f").classes("w-32")
                            go = ui.button("Start", on_click=lambda kind=kind: self.start(kind)).props("no-caps color=green-8")
                        self.fields[kind] = (a, v)
                        self.gos.append(go)
                ui.button("STOP", on_click=self.stop).props("no-caps color=red-9 size=xl").classes("grow min-h-[6rem]")
            self.state = ui.label("").classes("big")
            self.wheels = ui.label("").classes("hn-small")
            self.why = ui.label("").classes("font-bold")
            ui.label(f"At most {lim.distance_m:g} m, {lim.angle_deg:g}°, {lim.speed_turns_s:g} turns/s at the wheel (about "
                     f"{lim.speed_turns_s * fleet.all_moves.geometries[machine].circumference_m:.2f} m/s), in a pivot "
                     f"{lim.least_speed('pivot'):g} to {lim.pivot_speed_turns_s:g} turns/s, and {lim.seconds:g} s for "
                     f"a whole move. More is refused. A pivot's angle is what the wheels say: the true heading is not "
                     f"measured.").classes("hn-small")
            ui.label("The transmitter always wins: handover switch off, or enable off, stops all four wheels.").classes("law")
            # Below STOP, so that adding moves never shifts it.
            with ui.expansion(f"Route: up to {lim.route_moves:g} moves, one after another").classes("w-full"):
                self.rows, self.list = [], ui.column().classes("gap-1")
                with ui.row().classes("items-center gap-3"):
                    self.add = ui.button("Add a move", on_click=lambda: self.add_row()).props("no-caps outline dense")
                    self.go_route = ui.button("Start the route", on_click=self.start_route).props("no-caps color=green-8")
                ui.label(f"Each move has the limits above; the whole route {lim.route_seconds:g} s at most. It rests 1 to 3 s "
                         f"between moves and ends at the first move that does not end done. STOP, handover off or enable off "
                         f"end all of it, also between two moves.").classes("hn-small")
                self.add_row()
            with ui.row().classes("items-center gap-3"):
                self.chat = ui.switch("Chat may ask for moves", value=fleet.all_moves.chat_may[machine],
                                      on_change=lambda e: self.moves.set_chat(machine, e.value))
                self.chat_text = ui.label("")
            self.pilot = fleet.pilot if fleet.pilot is not None and fleet.pilot.machine == machine else None
            if self.pilot is not None:
                p = self.pilot
                with ui.row().classes("items-center gap-3"):
                    self.net = ui.switch("A net may steer", value=p.on, on_change=lambda e: p.set_on(e.value))
                    self.net_s = ui.select({s: f"{s} s" for s in pilot.CHOICES_S}, label="at most", value=int(p.seconds) if p.seconds in pilot.CHOICES_S else None,
                                           on_change=lambda e: p.set_seconds(e.value)).props("dense").classes("w-24")
                    self.net_text = ui.label("").classes("font-bold")
                with ui.row().classes("items-center gap-3"):
                    self.which = ui.select({k: f"net {k.upper()}" for k in pilot.LETTERS}, label="which net", value=p.way.net, on_change=lambda e: p.set_way(net=e.value)).props("dense").classes("w-24")
                    self.gain = ui.select({g: f"x{g:g}" for g in sorted({*pilot.GAINS, p.cfg.steer_gain})}, label="steering", value=p.way.gain,
                                          on_change=lambda e: p.set_way(gain=e.value)).props("dense").classes("w-24")
                    self.slower = ui.switch("Slower in turns", value=p.way.slower, on_change=lambda e: p.set_way(slower=e.value))
                    ui.button("As on 31 Dec: net A2, both off", on_click=lambda: p.set_way(pilot.LETTERS[0], 1.0, False)).props("no-caps outline dense")
                ui.label(f"These count from the next stretch on. Slower in turns: full speed up to a steering of {p.cfg.slow_from:g}, none at {p.cfg.stand_at:g} and above: it turns on "
                         f"the spot, AND NOTHING WATCHES THE SIDES OR THE REAR CORNERS THEN. That stays your hand.").classes("hn-small")
                ui.label(f"The net steers, forward at {p.cfg.speed_m_s:.2f} m/s. Once this is on, the handover switch is the whole control: to the Pi, and it GOES; back, and you "
                         f"drive. A stretch that ended by itself starts again only after handover back and on. Speed range MIDDLE. Off at every start of the program.").classes("hn-small")
            self.nothing = ui.label("").classes("font-bold")
            with ui.expansion("last ten moves and last routes", value=True).classes("w-full text-sm"):
                self.table = ui.html("", sanitize=False)

    def start(self, kind: str):
        a, v = self.fields[kind]
        try:
            self.moves.start(kind, a.value, v.value, "the page", self.page, self.machine)
        except DriveRefused as e:
            ui.notify(f"Not started: {e}", type="warning", multi_line=True)

    def add_row(self, kind: str = "straight", amount: float = 0.5, speed: float = 0.2):
        if len(self.rows) >= self.moves.limits.route_moves:
            return
        with self.list, ui.row().classes("items-center gap-3") as line:
            k = ui.select({"straight": "Straight, m", "pivot": "Pivot, degrees"}, value=kind).classes("w-36")
            a = ui.number(label="how far", value=amount, step=0.1 if kind == "straight" else 5).classes("w-24")
            v = ui.number(label="speed, turns/s", value=speed, min=0, max=self.moves.limits.pivot_speed_turns_s, step=0.05,
                          format="%.2f").classes("w-28")
            row = (line, k, a, v)
            ui.button("Remove", on_click=lambda: self.drop_row(row)).props("no-caps flat dense")

        def other_kind(e):                    # metres are no degrees: never keep the number
            a.set_value(0.5 if e.value == "straight" else 90)
            a.props(f"step={0.1 if e.value == 'straight' else 5}")
            v.set_value(USUAL[e.value])
        k.on_value_change(other_kind)
        self.rows.append(row)

    def drop_row(self, row):
        self.rows.remove(row)
        self.list.remove(row[0])

    def start_route(self):
        try:
            self.moves.start_route([(k.value, a.value, v.value) for _, k, a, v in self.rows], "the page", self.page, self.machine)
        except DriveRefused as e:
            ui.notify(f"Not started: {e}", type="warning", multi_line=True)

    def stop(self):
        try:
            text = self.moves.stop("the page", self.machine)
            if "NOT TO" in text:
                ui.notify(f"{text}. Use the transmitter's enable switch.", type="negative", multi_line=True)
        except DriveRefused as e:
            ui.notify(f"STOP NOT SENT: {e}. Use the transmitter's enable switch.", type="negative", multi_line=True)

    def _set(self, key, el, text):
        if self.last.get(key) != text:
            self.last[key] = text
            el.set_content(text) if isinstance(el, ui.html) else el.set_text(text)

    def update_net(self):
        p, s = self.pilot, self.pilot.status(self.moves.fleet.clock())
        if self.net.value != p.on:
            self.net.set_value(p.on)
        if self.net_s.value != p.seconds:
            self.net_s.set_value(int(p.seconds))
        for el, v in ((self.which, p.way.net), (self.gain, p.way.gain), (self.slower, p.way.slower)):
            if el.value != v:
                el.set_value(v)
        if self.last.get("net_mode") != self.moves.fleet.drive_on:
            self.last["net_mode"] = self.moves.fleet.drive_on
            self.net.set_enabled(self.last["net_mode"])
        self._set("net_text", self.net_text, "off" if s is None else
                  {"NET": f"THE NET STEERS, {s['left'] or 0:.0f} s left", "YOU": "You drive. HANDOVER ON STARTS IT", "WAIT": "it is about to START",
                   "STANDS": "it stands: handover back, then on again"}[s["who"]] + f" · {s['rule']}" +
                  (f" · not started: {s['not']}" if s["not"] else f" · last stretch: {s['why']}" if s["why"] else ""))

    def nothing_moves(self, chat_may: bool) -> str:
        """Before anybody sits on it (Task 27): that the Pi moves nothing, in one line, and only when it is so."""
        off = not self.moves.fleet.drive_on and not chat_may and (self.pilot is None or not self.pilot.on)
        return "THE PI MOVES NOTHING: drive mode, \"a net may steer\" and \"chat may ask\" are all off. Driving by radio works as ever." if off else ""

    def update(self):
        if self.pilot is not None:
            self.update_net()
        v = self.moves.view(self.machine)
        r, rt = v["running"], v["route"]
        on = r is not None or rt is not None
        way = f"ROUTE {rt['number']}, move {rt['at']} of {rt['of']} · " if rt else ""
        if self.last.get("on") != on:
            self.last["on"] = on
            self.box.classes(replace=f"hn-drive hn-moves w-full{' on' if on else ''}")
        if r:
            self._set("state", self.state, f"{way}{'STOPPING' if r['why'] else 'MOVING'}: {r['ask']}, asked by "
                      f"{'your handover switch' if r['kind'] == STEER else 'chat' if r['who'] == 'chat' else 'this page' if r['owner'] == self.page else 'another page'} · "
                      f"stops by itself in {r['left']:.0f} s at most")
            self._set("wheels", self.wheels, r["why"] or so_far_words(r))
        elif rt:
            self._set("state", self.state, f"{way}done, the next one is about to START · ends by itself in {rt['left']:.0f} s at most")
            self._set("wheels", self.wheels, rt["why"] or rt["ask"])
        else:
            self._set("state", self.state, "Not moving")
            d = v["history"][0] if v["history"] else None
            self._set("wheels", self.wheels, "" if d is None or d["why"] == "done" else
                      f"THE LAST MOVE ENDED EARLY ({d['ask']}): {d['why']}. {did_words(d)}")
        self._set("nothing", self.nothing, self.nothing_moves(v["chat_may"]))
        ready = not on and v["refusal"] is None
        if self.last.get("ready") != ready:
            self.last["ready"] = ready
            for go in (*self.gos, self.go_route):
                go.set_enabled(ready)
        self._set("why", self.why, "" if on else "Ready" if ready else f"Start is off: {v['refusal']}")
        if self.last.get("mode") != self.moves.fleet.drive_on:
            self.last["mode"] = self.moves.fleet.drive_on
            self.chat.set_enabled(self.last["mode"])
        if self.chat.value != v["chat_may"]:
            self.chat.set_value(v["chat_may"])
        if self.last.get("chat") != v["chat_may"]:
            self.last["chat"] = v["chat_may"]
            self.chat_text.classes(replace="chaton" if v["chat_may"] else "")
        self._set("chat_text", self.chat_text, "CHAT MAY MOVE THIS ROBOT, with the same limits and checks" if v["chat_may"] else
                  "off: chat can only look (off at every start of the program)")
        e = html.escape
        rows = "".join(f"<tr><td>{clock(d['wall'])}</td><td><b>{e(d['who'])}</b></td><td>{e(d['ask'])}</td><td>{d['seconds']:.1f} s"
                       f"</td><td>{e(d['why'])}</td><td>{e(did_words(d))}<br>{e(step_words(d))}<br><small>{e(wheel_words(d))}</small></td></tr>"
                       for d in v["history"])
        routes = "".join(f"<div>{clock(d['wall'])} <b>route {d['number']}</b>, {e(d['who'])}: {e(d['ask'])}: {d['seconds']:.1f} s: "
                         f"<b>{e(route_end_words(d))}</b></div>" for d in v["routes"])
        self._set("table", self.table, routes + f"<table>{rows}</table>" if rows else "none since the program started")


class RecPanel:
    """Record a drive of one machine: Start, Stop, and the files. The Pi only listens."""

    def __init__(self, machine: str, fleet: Fleet):
        self.machine, self.fleet, self.last = machine, fleet, {}
        with ui.element("div").classes("hn-rec w-full") as self.box:
            with ui.row().classes("items-center gap-3"):
                self.btn = ui.button("Record", on_click=self.press).props("no-caps color=red-9")
                self.now = ui.label("").classes("font-bold")
            self.auto = ui.label("").classes("hn-small")
            with ui.expansion("recordings").classes("w-full text-sm") as self.fold:
                self.files = ui.html("", sanitize=False)

    def press(self):
        try:
            if self.fleet.recorder.view(self.machine):
                self.fleet.record_stop(self.machine)
            else:
                self.fleet.record_start(self.machine)
        except (RecordError, LookupError) as e:
            ui.notify(f"Recording: {e}", type="warning", multi_line=True)

    def update(self):
        rec = self.fleet.recorder
        v, a = rec.view(self.machine), rec.view(self.machine, auto=True)
        every = f"RECORDING THIS DRIVE BY ITSELF {hms(a['seconds'])} · {size_words(a['bytes'])}" if a else ""
        if a and a["lost"]:
            every += f" · {a['lost']} LINES LOST"
        if self.last.get("auto") != every:
            self.last["auto"] = every
            self.auto.set_text(every or "Every drive is recorded by itself, from enable on to enable off (its file ends in _auto).")
        text = (f"RECORDING {hms(v['seconds'])} · {size_words(v['bytes'])}" +
                (f" · {v['lost']} LINES LOST" if v["lost"] else "") if v else
                f"Not recording. A recording stops by itself after {rec.limit_s / 3600:g} h or {rec.limit_bytes / 1e6:g} MB.")
        if self.last.get("text") != text:
            self.last["text"] = text
            self.now.set_text(text)
        if self.last.get("on") != bool(v):
            self.last["on"] = bool(v)
            self.btn.set_text("Stop recording" if v else "Record")
            self.box.classes(replace="hn-rec w-full on" if v else "hn-rec w-full")
        if self.last.get("version") != rec.version:
            self.last["version"] = rec.version
            items = [d for d in rec.items() if d["machine"] in (self.machine, "?")]
            self.fold.set_text(f"recordings ({len(items)})")
            rows = []
            for d in items[:RECORDINGS_SHOWN]:
                e = html.escape(d["name"])
                t = "-" if d.get("seconds") is None else hms(d["seconds"])
                get = "running" if d["running"] else f"<a href='/api/fleet/recordings/{e}' download>download</a>"
                note = "by itself" if d["name"].endswith("_auto.jsonl") else ""
                note += "" if d["whole"] or d["running"] else " cut off (no end line)"
                size = "" if d["running"] else size_words(d["bytes"])
                rows.append(f"<tr><td>{e}</td><td>{'' if d['running'] else t}</td><td>{size}</td><td>{get}</td>"
                            f"<td>{note}</td></tr>")
            more = (f"<div>and {len(items) - RECORDINGS_SHOWN} older, in {html.escape(str(rec.folder))}</div>"
                    if len(items) > RECORDINGS_SHOWN else "")
            self.files.set_content(f"<table>{''.join(rows)}</table>{more}" if rows else "none yet")


class SonarPanel:
    """The six distances as the robot has them, front above rear, and what the obstacle stop last did. Two things to
    do here: how close a move may come, and to open a way that an obstacle stop closed. Both are Scott's; chat has neither."""

    def __init__(self, machine: str, fleet: Fleet):
        self.machine, self.fleet, self.last = machine, fleet, None
        with ui.element("div").classes("hn-sonar w-full"):
            self.body = ui.html("", sanitize=False)
            g = fleet.guard
            self.open = {side: ui.button(f"Open the way {WAY[side]}", on_click=lambda side=side: self.open_way(side)).props("no-caps color=orange-9")
                         for side in sonar.SIDES}
            with ui.row().classes("w-full items-center gap-3 no-wrap"):
                self.near = ui.label("").classes("w-64")
                self.slider = ui.slider(min=g.least_mm // 10, max=sonar.MOST_NEAR_MM // 10, step=1, value=g.near_mm // 10).props("label").classes("grow")
                self.slider.on("change", lambda e: self.set_near(e.args), throttle=0)       # when it is let go
            self.shown = g.near_mm
            for b in self.open.values():
                b.set_visibility(False)

    def set_near(self, cm):
        self.fleet.guard.set_near(float(cm) * 10, sonar.BY_PAGE)

    def open_way(self, side: str):
        self.fleet.guard.open_way(side)
        there = self.fleet.all_moves.obstacles[self.machine].get(side)
        ui.notify(f"The way {WAY[side]} is open again" + (f", but the sensors still see something: {obstacle_words(side, there)}" if there else
                                                         ". The sensors see nothing near there: look yourself before a move"), type="warning", multi_line=True)

    def html(self, now: float) -> str:
        s, v = self.fleet.sonar, self.fleet.sonar.view(now)

        def tile(i):
            words = sonar.place_words(i, v)
            kind = " bad" if words in ("no answer", "too close") else " none" if words in ("nothing", "not fitted", "-") else ""
            return f'<div class="tile{kind}">{words}</div>'
        rows = "".join(f"<div>{side}</div>" + "".join(tile(i) for i in ix) for side, ix in sonar.OF_SIDE.items())
        quiet = "" if v["mm"] else (f"<div><b>No reading from the sensor board{': ' + html.escape(v['error']) if v['error'] else ''}</b></div>")
        o = self.fleet.all_moves.last_obstacle[self.machine]
        there = "".join(f"<div><b>In the way: {html.escape(obstacle_words(*o))}</b></div>" for o in self.fleet.all_moves.obstacles[self.machine].items())
        there += "".join(f"<div><b>{html.escape(closed_words(*x)[0].upper() + closed_words(*x)[1:])}.</b></div>" for x in self.fleet.all_moves.closed[self.machine].items())
        return ("<b>Distance sensors</b> " + ('<span class="fake">STAND-IN VALUES, no sensor is attached</span>' if s.standin else "") +
                f'<div class="grid">{rows}</div>{quiet}{there}<div>{html.escape(sonar.rule_words(self.fleet.guard))}</div>'
                f'<div class="hn-small">{html.escape(sonar.last_words(o))}</div>'
                f'<div class="hn-small">Where they sit: {html.escape(sonar.where_words(self.fleet.guard.places) or "not in the settings")}.'
                f'{"" if self.fleet.guard.overhang_known else " How far the robot stands out beyond them is not measured yet: until then nothing under 20 cm."}</div>')

    def update(self, now: float):
        g, shut = self.fleet.guard, self.fleet.all_moves.closed[self.machine]
        for side, b in self.open.items():
            b.set_visibility(side in shut)
        self.near.set_text(f"How close: {g.near_words()}")
        if self.shown != g.near_mm:                  # the dial, or another page
            self.shown = g.near_mm
            self.slider.set_value(g.near_mm // 10)
        text = self.html(now)
        if text != self.last:
            self.last = text
            self.body.set_content(text)


class DeadBanner:
    """The machine's red banner: every wheel of it with a latched fault, or pushed without counts. Under it, in orange, one line
    for the chips whose last start was not a plain power-on; then the wheels' own stops, counted, the newest first."""

    def __init__(self):
        self.els = [ui.html("", sanitize=False).classes(f"{c} w-full") for c in ("hn-dead", "hn-start", "hn-own")]
        for el in self.els:
            el.set_visibility(False)
        self.last = [""] * len(self.els)

    def update(self, nodes: list[dict]):
        red = [t for n in nodes for t in (fault_mark(n), (n.get("dead") or {}).get("text")) if t]
        starts = [t for n in nodes if (t := start_mark(n))]
        own = own_stop_lines(nodes)
        for i, body in enumerate(("".join(f"<div>{html.escape(t)}</div>" for t in red), html.escape(" · ".join(starts)),
                                  "".join(f"<div>{html.escape(t)}</div>" for t in own))):
            if body != self.last[i]:
                self.last[i] = body
                self.els[i].set_content(body)
                self.els[i].set_visibility(bool(body))


class TxPanel:
    """One transmitter panel for a machine, from its radio-mode nodes' C lines."""

    def __init__(self):
        self.el = ui.html("", sanitize=False).classes("hn-tx w-full")
        self.persist = transmitter.Persist()
        self.last = None

    def update(self, nodes: list[dict], now: float):
        p = transmitter.panel(nodes)
        disagree = self.persist.filter(p["disagree"], now)
        e = html.escape
        if not p["sources"]:
            body = ("<b>Transmitter</b>: no node of this machine is sending channel lines "
                    "(C lines come in radio mode only).")
            if p["silent"]:
                body += f" In radio mode with no recent C line: {e(', '.join(p['silent']))}."
        else:
            named = [c for c in p["channels"] if c["role"]]
            others = [c for c in p["channels"] if not c["role"]]
            tiles = "".join(f"<div class='tile'><div class='k'>{e(c['role'])} <span class='dim'>ch {c['ch']}</span>"
                            f"</div><div class='v'>{e(c['text'] or '-')}</div><div class='dim'>{c['us']} us</div></div>"
                            for c in named)
            rest = " · ".join(f"{c['ch']}: {c['us']}" for c in others)
            links = ", ".join(f"{e(k)} {e(w or '-')}" for k, w in p["rx"].items())
            body = (f"<b>Transmitter</b>, as the nodes see it (from {e(', '.join(p['sources']))}) · "
                    f"link: {links}")
            if disagree:
                body += "".join(f"<div class='bad'>NODES DISAGREE: {e(t)}</div>" for t in disagree)
            body += f"<div class='tiles'>{tiles}</div><div>other channels (us): {e(rest)}</div>"
            levels = sorted(set(p["sw_on"].values()))
            lvl = " or ".join(str(v) for v in levels)
            lvl_src = "each node's own setting" if p["sw_on_read"] else "the node's default; not yet read from every node"
            body += (f"<div class='dim'>Names from each node's channel settings. A switch counts as on above {lvl} us "
                     f"({lvl_src}). Signal: channel 14 on the FS-A8S. "
                     "Link ok means frames are changing, not that someone is driving.</div>")
        if body != self.last:
            self.last = body
            self.el.set_content(body)


def port_html(n: dict) -> str:
    """The card's port line: Scott's name for the port, Linux's name small. Empty when not on USB."""
    port = n.get("port")
    if not port:
        return ""
    name = n.get("port_name")
    e = html.escape
    return f"{e(name)} port <small>{e(port)}</small>" if name else f"port <small>{e(port)}</small>"


def drive_words(fleet: Fleet) -> str:
    if not fleet.drive_on:
        return "drive mode is off: this program sends no motion commands"
    chips = ", ".join(sorted(c.replace(":", "")[-4:] for c in fleet.drive_config.chips)) or "no chip"
    if fleet.all_moves:
        lim = fleet.all_moves.limits
        return (f"BOUNDED MOVES ARE ON for {', '.join(fleet.all_moves.geometries)}: at most {lim.distance_m:g} m, {lim.angle_deg:g}°, "
                f"{lim.speed_turns_s:g} turns/s ({lim.pivot_speed_turns_s:g} in a pivot), {lim.seconds:g} s. Brain drive list: {chips}")
    return f"BRAIN DRIVE IS ON for {chips}, limit {fleet.drive_config.limit:.2f} turns/s, {fleet.drive_config.seconds:g} s for one Start"


def power_ask(action: str, power):
    """The confirm for the Pi's own power; `power(action)` does it or raises PowerRefused."""
    with ui.dialog() as dlg, ui.card().classes("max-w-[28rem]"):
        ui.label(f"{action.capitalize()} the Pi?").classes("font-bold text-lg")
        ui.label(pipower.WARNING).classes("font-bold text-red-8")
        for i, step in enumerate(pipower.STEPS[action], 1):
            ui.label(f"{i}. {step}" if len(pipower.STEPS[action]) > 1 else step).classes("text-sm")
        if action == "shut down":
            ui.label(pipower.AGAIN).classes("text-sm text-gray-600")

        async def go():
            dlg.close()
            try:
                await run.io_bound(power, action)
            except pipower.PowerRefused as e:
                ui.notify(f"Not done: {e}", type="negative", multi_line=True)
            else:
                ui.notify(f"The Pi will {action} now", type="warning")

        with ui.row():
            ui.button(f"Enable and handover are off: {action}", on_click=go).props("no-caps color=red-9")
            ui.button("Cancel", on_click=dlg.close).props("no-caps flat")
    dlg.open()


def build(fleet: Fleet, layouts: list[Layout], power=None):
    """power: a function taking "shut down" or "restart" (pipower.request); None, or --read-only: no such buttons."""
    @ui.page("/")
    def index():
        ui.add_css(CSS)
        ui.page_title("hovernode-fleet")
        client = ui.context.client
        if fleet.drive_config:
            ui.add_body_html(BEAT_JS)
            ui.on("hn_beat", lambda _=None: fleet.page_beat(client.id), args=[])
            client.on_disconnect(lambda: fleet.page_gone(client.id))
        with ui.column().classes("w-full max-w-5xl mx-auto p-2 gap-3"):
            with ui.row().classes("items-baseline gap-3"):
                ui.label("hovernode-fleet").classes("hn-title")
                head = ui.label("").classes("text-sm text-gray-600")
            mode = ModePanel(fleet) if fleet.drive_config else None
            if fleet.drive_config is None and not fleet.read_only:
                ui.label(f"Drive mode can not be turned on: {fleet.drive_error or 'no drive list'}").classes("font-bold")
            body = ui.column().classes("w-full gap-4")
            if power is not None and not fleet.read_only:
                with ui.row().classes("gap-2"):
                    ui.button("Shut the Pi down…", on_click=lambda: power_ask("shut down", power)).props(
                        "dense no-caps outline color=red-9")
                    ui.button("Restart the Pi…", on_click=lambda: power_ask("restart", power)).props(
                        "dense no-caps outline color=red-9")
            up = ui.label("").classes("hn-small") if power is not None else None
            foot = ui.label("").classes("hn-foot")
        state = {"sig": None, "cards": {}, "tx": {}, "rec": {}, "moves": {}, "sonar": None, "dead": {}, "t": time.monotonic(), "n": 0, "busy": 0.0, "worst": 0.0,
                 "since": time.monotonic(), "foot": None, "up": 0.0}

        def rebuild(nodes):
            placed, unplaced = place(nodes, layouts)
            body.clear()
            state["sonar"] = None
            cards, txs, recs, deads, moves = {}, {}, {}, {}, {}
            kept = {d["machine"] for d in fleet.recorder.items()} if fleet.recorder is not None else set()
            with body:
                for lay in layouts:
                    cells = placed[lay.machine]
                    if not cells:
                        if lay.machine in kept:       # nothing attached (the robot unplugged): its recordings all the same
                            ui.label(f"{lay.title}: no node seen since this program started").classes("text-lg font-bold")
                            recs[lay.machine] = RecPanel(lay.machine, fleet)
                        continue
                    ui.label(lay.title).classes("text-lg font-bold")
                    deads[lay.machine] = DeadBanner()
                    if fleet.all_moves and lay.machine in fleet.all_moves.geometries:
                        moves[lay.machine] = MovesPanel(lay.machine, fleet, client.id)
                        if fleet.sonar is not None and fleet.guard.machine == lay.machine:
                            state["sonar"] = SonarPanel(lay.machine, fleet)
                    if fleet.recorder is not None:
                        recs[lay.machine] = RecPanel(lay.machine, fleet)
                    txs[lay.machine] = TxPanel()
                    ui.label("▲ FRONT ▲").classes("hn-front w-full")
                    grid = ui.element("div").classes("hn-machine w-full").style(
                        f"grid-template-columns:repeat({lay.cols}, minmax(0, 1fr))")
                    with grid:
                        for r in range(lay.rows):
                            for c in range(lay.cols):
                                with ui.element("div").style(f"grid-row:{r + 1}; grid-column:{c + 1}"):
                                    for n in cells.get((r, c), []):
                                        cards[n["chip"]] = NodeCard(n["chip"], fleet, client.id)
                if unplaced:
                    ui.label("Unplaced (no machine, or a position the layout does not know)").classes(
                        "text-lg font-bold")
                    with ui.element("div").classes("hn-machine w-full").style(
                            "grid-template-columns:repeat(auto-fill, minmax(280px, 1fr))"):
                        for n in unplaced:
                            cards[n["chip"]] = NodeCard(n["chip"], fleet, client.id)
                if not nodes:
                    ui.label("No nodes found yet.").classes("text-lg")
            state["cards"], state["tx"], state["rec"], state["dead"] = cards, txs, recs, deads
            state["moves"] = moves

        def tick():
            now = time.monotonic()
            wall = time.time()
            dt, state["t"] = now - state["t"], now
            nodes = fleet.snapshot()
            if mode is not None:
                mode.update()
            sig = (fleet.drive_on, *((n["chip"], n.get("machine"), n.get("position")) for n in nodes))
            if sig != state["sig"]:
                state["sig"] = sig
                head.set_text(drive_words(fleet) + (" · read-only" if fleet.read_only else
                                                    " · configure: Identify, name, machine, position, mode, Save"))
                rebuild(nodes)
            for n in nodes:
                card = state["cards"].get(n["chip"])
                if card:
                    card.update(n, dt, wall)
            for machine, tx in state["tx"].items():
                tx.update([n for n in nodes if n.get("machine") == machine], now)
            for machine, banner in state["dead"].items():
                banner.update([n for n in nodes if n.get("machine") == machine])
            for mp in state["moves"].values():
                mp.update()
            if state["sonar"] is not None:
                state["sonar"].update(now)
            for rec in state["rec"].values():
                rec.update()
            browsers = sum(1 for c in Client.instances.values() if c.has_socket_connection)
            fleet.browsers = browsers
            ft = (f"{browsers} browser{'s' if browsers != 1 else ''} connected · {len(nodes)} node"
                  f"{'s' if len(nodes) != 1 else ''} · interface versions {IFACE_WORDS} · "
                  f"{'read-only' if fleet.read_only else 'configure on'}")
            if up is not None and now >= state["up"]:
                state["up"] = now + 20
                s = pipower.uptime_s()
                up.set_text("" if s is None else pipower.uptime_words(s))
            if ft != state["foot"]:
                state["foot"] = ft
                foot.set_text(ft)
            # How the page keeps up: ticks per second and time spent per tick, logged every 30 s per browser.
            took = time.monotonic() - now
            state["n"] += 1
            state["busy"] += took
            state["worst"] = max(state["worst"], took)
            span = now - state["since"]
            if span >= 30:
                log.info("page: %.1f ticks/s, tick %.1f ms mean, %.1f ms worst, %d nodes, %d browsers",
                         state["n"] / span, 1000 * state["busy"] / state["n"], 1000 * state["worst"], len(nodes),
                         browsers)
                state.update(n=0, busy=0.0, worst=0.0, since=now)

        ui.timer(UPDATE_S, tick)
