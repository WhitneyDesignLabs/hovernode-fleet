"""The page: every node laid out like its machine, front at the top, updated ten times a second.

Per node: speed and target, who is commanding, the radio link in the contract's sense, the drive state, the last
stop with its age, the node's last `#` line, its recent events, and (unless --read-only) Identify, the three text
settings and a Save that asks first. Per machine: one transmitter panel from the nodes' C lines.
Plain and readable from across a bench. NiceGUI.
"""
from __future__ import annotations

import html
import logging
import time

from nicegui import Client, ui

from . import transmitter
from .fleet import Fleet
from .layout import Layout, place
from .protocol import PH_TEXT, RX_BAD, SUPPORTED_IFACE, RefusedLine, fault_words, rx_text, stop_words, text_problem

log = logging.getLogger("hovernode_fleet")

PX_PER_TURN = 90         # how far the tread stripes move per wheel turn
UPDATE_S = 0.1
EVENTS_ON_CARD = 4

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
.hn-badge { font-size:.75rem; font-weight:700; padding:1px 6px; border-radius:4px; color:#fff; }
.b-stale { background:#c62828; } .b-restart { background:#ef6c00; } .b-sim { background:#6a1b9a; }
.b-standin { background:#455a64; } .b-setup { background:#ad1457; } .b-mismatch { background:#000; }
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
.hn-foot { font-size:.85rem; color:#555; }
@media (max-width: 640px) { .hn-speed { font-size:1.6rem; } .hn-tread { height:80px; width:36px; } }
"""


def fmt(v, nd=2, sign=True):
    if v is None:
        return "-"
    if abs(v) < 0.5 * 10 ** -nd:
        v = 0.0                    # never "-0.00"
    return f"{v:+.{nd}f}" if sign else f"{v:.{nd}f}"


def ago(seconds: float | None) -> str:
    if seconds is None:
        return "-"
    s = max(0, int(seconds))
    if s < 90:
        return f"{s} s ago"
    if s < 90 * 60:
        return f"{s // 60} min ago"
    return f"{s / 3600:.1f} h ago"


def clock(t: float) -> str:
    return time.strftime("%H:%M:%S", time.localtime(t))


class NodeCard:
    FACTS = ("mode", "commanding", "radio", "drive", "duty", "brake", "fault", "last stop", "boot", "speed limit")

    def __init__(self, chip: str, fleet: Fleet):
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
            self.hashline = ui.label("").classes("hn-hash")
            self.reply = ui.label("").classes("hn-small")
            self.events = ui.html("", sanitize=False).classes("hn-events")
            with ui.expansion("all events (last 50)").classes("w-full text-sm"):
                self.allevents = ui.html("", sanitize=False).classes("hn-events")
            self.small = ui.label("").classes("hn-small")
            if not fleet.read_only:
                with ui.row().classes("gap-2 mt-1"):
                    ui.button("Identify", on_click=self.identify).props("dense no-caps outline")
                    ui.button("Name, machine, position…", on_click=self.edit).props("dense no-caps outline")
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

        badges = []
        if not n["connected"]:
            badges.append(("DISCONNECTED", "b-stale"))
        elif n["stale"]:
            badges.append((f"STALE {n['age']:.0f} s" if n["age"] is not None else "STALE", "b-stale"))
        if n["iface_ok"] is False:
            badges.append((f"INTERFACE {n['iface']}, NOT SUPPORTED (this program speaks {SUPPORTED_IFACE})", "b-iface"))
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
                  (" restarted" if n["restarted_recently"] else ""))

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

        f = self.facts
        mode = n.get("mode")
        self._set("mode", f["mode"], {"ibus": "radio (ibus)", None: "-"}.get(mode, mode))
        self._set("commanding", f["commanding"], n["commander"])
        self._cls("commanding", f["commanding"], "hn-v who")
        if mode == "ibus":
            rx = rx_text(n.get("rx"), n.get("rxsame"))
            bad = n.get("rx") in RX_BAD
        else:
            rx, bad = "not in radio mode", False
        self._set("radio", f["radio"], rx)
        self._cls("radio", f["radio"], "hn-v" + (" bad" if bad else ""))
        if mode in ("ibus", "pot"):
            drive = (f"enable {'ON' if n.get('en') else 'off'} · {'armed' if n.get('arm') else 'not armed'} · "
                     f"{PH_TEXT.get(n.get('ph'), n.get('ph') or '-')}")
        else:
            drive = "serial: no enable, no arming"
        self._set("drive", f["drive"], drive)
        self._set("duty", f["duty"], f"{fmt(n['duty'], 1, False)} %  (cap {fmt(n['cap'], 0, False)})")
        self._set("brake", f["brake"], "-" if n["brake"] is None else ("ON" if n["brake"] else "off"))
        self._set("fault", f["fault"], fault_words(n["flt"]))
        self._cls("fault", f["fault"], "hn-v" + (" bad" if n["flt"] else ""))
        if n["stops"] is None:
            ls = "-"
        elif n["stops"] == 0:
            ls = "no stop since boot"
        else:
            when = ago(wall - n["stop_at"]) if n.get("stop_at") else "before this program attached"
            ls = f"{stop_words(n['stop'])}, {when}  ({n['stops']} since boot)"
        self._set("last stop", f["last stop"], ls)
        self._set("boot", f["boot"], f"{n['boot'] if n['boot'] is not None else '-'}  rst {n.get('rst') or '-'}  "
                                     f"up {fmt((n['ms'] or 0) / 1000, 0, False)} s")
        unl = n.get("unlock")
        sm = n.get("cfg", {}).get("speed_max")
        self._set("speed limit", f["speed limit"],
                  ("-" if unl is None else ("UNLOCKED" if unl else "locked")) +
                  (f", top speed {sm:g} turns/s" if isinstance(sm, (int, float)) else ""))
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
        age = n["age"]
        self._set("small", self.small,
                  f"last line {age:.1f} s ago · lines {n['lines']} · dropped {n['dropped']} · other {n['unknown']}"
                  + (f" · withheld {n['secret']}" if n["secret"] else "")
                  + (f" · unsupported {n['unsupported']}" if n["unsupported"] else "")
                  + f" · fw {n.get('fw') or '-'} iface {n.get('iface') or '-'}"
                  if age is not None else "no line yet")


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
            body += ("<div class='dim'>Names from each node's channel settings. A switch counts as on above 1700 us "
                     "(the node's default; its own setting is not read). Signal: channel 14 on the FS-A8S. "
                     "Link ok means frames are changing, not that someone is driving.</div>")
        if body != self.last:
            self.last = body
            self.el.set_content(body)


def build(fleet: Fleet, layouts: list[Layout]):
    @ui.page("/")
    def index():
        ui.add_css(CSS)
        ui.page_title("hovernode-fleet")
        with ui.column().classes("w-full max-w-5xl mx-auto p-2 gap-3"):
            with ui.row().classes("items-baseline gap-3"):
                ui.label("hovernode-fleet").classes("hn-title")
                ui.label("this program sends no motion commands" +
                         (" · read-only" if fleet.read_only else
                          " · configure: Identify, name, machine, position, Save")).classes("text-sm text-gray-600")
            body = ui.column().classes("w-full gap-4")
            foot = ui.label("").classes("hn-foot")
        state = {"sig": None, "cards": {}, "tx": {}, "t": time.monotonic(), "n": 0, "busy": 0.0, "worst": 0.0,
                 "since": time.monotonic(), "foot": None}

        def rebuild(nodes):
            placed, unplaced = place(nodes, layouts)
            body.clear()
            cards, txs = {}, {}
            with body:
                for lay in layouts:
                    cells = placed[lay.machine]
                    if not cells:
                        continue
                    ui.label(lay.title).classes("text-lg font-bold")
                    txs[lay.machine] = TxPanel()
                    ui.label("▲ FRONT ▲").classes("hn-front w-full")
                    grid = ui.element("div").classes("hn-machine w-full").style(
                        f"grid-template-columns:repeat({lay.cols}, minmax(0, 1fr))")
                    with grid:
                        for r in range(lay.rows):
                            for c in range(lay.cols):
                                with ui.element("div").style(f"grid-row:{r + 1}; grid-column:{c + 1}"):
                                    for n in cells.get((r, c), []):
                                        cards[n["chip"]] = NodeCard(n["chip"], fleet)
                if unplaced:
                    ui.label("Unplaced (no machine, or a position the layout does not know)").classes(
                        "text-lg font-bold")
                    with ui.element("div").classes("hn-machine w-full").style(
                            "grid-template-columns:repeat(auto-fill, minmax(280px, 1fr))"):
                        for n in unplaced:
                            cards[n["chip"]] = NodeCard(n["chip"], fleet)
                if not nodes:
                    ui.label("No nodes found yet.").classes("text-lg")
            state["cards"], state["tx"] = cards, txs

        def tick():
            now = time.monotonic()
            wall = time.time()
            dt, state["t"] = now - state["t"], now
            nodes = fleet.snapshot()
            sig = tuple((n["chip"], n.get("machine"), n.get("position")) for n in nodes)
            if sig != state["sig"]:
                state["sig"] = sig
                rebuild(nodes)
            for n in nodes:
                card = state["cards"].get(n["chip"])
                if card:
                    card.update(n, dt, wall)
            for machine, tx in state["tx"].items():
                tx.update([n for n in nodes if n.get("machine") == machine], now)
            browsers = sum(1 for c in Client.instances.values() if c.has_socket_connection)
            fleet.browsers = browsers
            ft = (f"{browsers} browser{'s' if browsers != 1 else ''} connected · {len(nodes)} node"
                  f"{'s' if len(nodes) != 1 else ''} · interface version {SUPPORTED_IFACE} · "
                  f"{'read-only' if fleet.read_only else 'configure on'}")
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
