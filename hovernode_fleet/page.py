"""The page: every node laid out like its machine, front at the top, updated ten times a second. Read-only.

Plain and readable from across a bench, usable on a phone. NiceGUI, on trial (Task 3).
"""
from __future__ import annotations

import logging
import time

from nicegui import ui

from .fleet import Fleet
from .layout import Layout, place
from .protocol import fault_words, stop_words

log = logging.getLogger("hovernode_fleet")

PX_PER_TURN = 90         # how far the tread stripes move per wheel turn
UPDATE_S = 0.1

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
.hn-body { display:flex; gap:12px; align-items:center; margin-top:6px; }
.hn-tread { width:44px; height:110px; border:3px solid #222; border-radius:8px; flex:none;
  background-image: repeating-linear-gradient(0deg, #333 0 10px, #9e9e9e 10px 22px); }
.hn-dir { font-size:1.4rem; font-weight:800; width:5.5rem; text-align:center; flex:none; white-space:nowrap; }
.hn-speed { font-size:2.0rem; font-weight:800; font-variant-numeric:tabular-nums; line-height:1.1; }
.hn-unit { font-size:.9rem; font-weight:400; color:#555; }
.hn-target { font-size:1.05rem; font-variant-numeric:tabular-nums; color:#333; }
.hn-facts { display:grid; grid-template-columns:auto 1fr; gap:1px 8px; margin-top:6px; font-size:.95rem; }
.hn-k { color:#666; } .hn-v { font-weight:600; overflow-wrap:anywhere; }
.hn-v.bad { color:#c62828; }
.hn-small { font-size:.8rem; color:#666; margin-top:4px; font-variant-numeric:tabular-nums; }
@media (max-width: 640px) { .hn-speed { font-size:1.6rem; } .hn-tread { height:80px; width:36px; } }
"""


def fmt(v, nd=2, sign=True):
    if v is None:
        return "-"
    return f"{v:+.{nd}f}" if sign else f"{v:.{nd}f}"


class NodeCard:
    FACTS = ("mode", "duty", "brake", "fault", "last stop", "boot")

    def __init__(self, chip: str):
        self.chip = chip
        self.offset = 0.0
        self.last = {}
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
            self.small = ui.label("").classes("hn-small")

    def _set(self, key, el, text):
        if self.last.get(key) != text:
            self.last[key] = text
            if isinstance(el, ui.html):
                el.set_content(text)
            else:
                el.set_text(text)

    def update(self, n: dict, dt: float):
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
        key = tuple(badges)
        if self.last.get("badges") != key:
            self.last["badges"] = key
            self.badges.clear()
            with self.badges:
                for text, cls in badges:
                    ui.label(text).classes(f"hn-badge {cls}")
        cls = "hn-card" + (" stale" if n["stale"] else "") + (" restarted" if n["restarted_recently"] else "")
        if self.last.get("cls") != cls:
            self.last["cls"] = cls
            self.card.classes(replace=cls)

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
        self._set("mode", f["mode"], n.get("mode") or "-")
        self._set("duty", f["duty"], f"{fmt(n['duty'], 1, False)} %  (cap {fmt(n['cap'], 0, False)})")
        self._set("brake", f["brake"], "-" if n["brake"] is None else ("ON" if n["brake"] else "off"))
        fw = fault_words(n["flt"])
        self._set("fault", f["fault"], fw)
        f["fault"].classes(replace="hn-v" + (" bad" if n["flt"] else ""))
        self._set("last stop", f["last stop"], f"{stop_words(n['stop'])}  ({n['stops'] if n['stops'] is not None else '-'} stops)")
        self._set("boot", f["boot"], f"{n['boot'] if n['boot'] is not None else '-'}  rst {n.get('rst') or '-'}  up {fmt((n['ms'] or 0) / 1000, 0, False)} s")
        age = n["age"]
        self._set("small", self.small,
                  f"last line {age:.1f} s ago · lines {n['lines']} · dropped {n['dropped']} · other {n['unknown']}"
                  + (f" · withheld {n['secret']}" if n["secret"] else "") + f" · fw {n.get('fw') or '-'}"
                  if age is not None else "no line yet")


def build(fleet: Fleet, layouts: list[Layout]):
    @ui.page("/")
    def index():
        ui.add_css(CSS)
        ui.page_title("hovernode-fleet")
        with ui.column().classes("w-full max-w-5xl mx-auto p-2 gap-3"):
            with ui.row().classes("items-baseline gap-3"):
                ui.label("hovernode-fleet").classes("hn-title")
                ui.label("watching only: this program sends no motion commands").classes("text-sm text-gray-600")
            body = ui.column().classes("w-full gap-4")
        state = {"sig": None, "cards": {}, "t": time.monotonic(), "n": 0, "busy": 0.0, "worst": 0.0,
                 "since": time.monotonic()}

        def rebuild(nodes):
            placed, unplaced = place(nodes, layouts)
            body.clear()
            cards = {}
            with body:
                for lay in layouts:
                    cells = placed[lay.machine]
                    if not cells:
                        continue
                    ui.label(lay.title).classes("text-lg font-bold")
                    ui.label("▲ FRONT ▲").classes("hn-front w-full")
                    grid = ui.element("div").classes("hn-machine w-full").style(
                        f"grid-template-columns:repeat({lay.cols}, minmax(0, 1fr))")
                    with grid:
                        for r in range(lay.rows):
                            for c in range(lay.cols):
                                with ui.element("div").style(f"grid-row:{r + 1}; grid-column:{c + 1}"):
                                    for n in cells.get((r, c), []):
                                        cards[n["chip"]] = NodeCard(n["chip"])
                if unplaced:
                    ui.label("Unplaced (no machine, or a position the layout does not know)").classes(
                        "text-lg font-bold")
                    with ui.element("div").classes("hn-machine w-full").style(
                            "grid-template-columns:repeat(auto-fill, minmax(280px, 1fr))"):
                        for n in unplaced:
                            cards[n["chip"]] = NodeCard(n["chip"])
                if not nodes:
                    ui.label("No nodes found yet.").classes("text-lg")
            state["cards"] = cards

        def tick():
            now = time.monotonic()
            dt, state["t"] = now - state["t"], now
            nodes = fleet.snapshot()
            sig = tuple((n["chip"], n.get("machine"), n.get("position")) for n in nodes)
            if sig != state["sig"]:
                state["sig"] = sig
                rebuild(nodes)
            for n in nodes:
                card = state["cards"].get(n["chip"])
                if card:
                    card.update(n, dt)
            # How the page keeps up: ticks per second and time spent per tick, logged every 30 s per browser.
            took = time.monotonic() - now
            state["n"] += 1
            state["busy"] += took
            state["worst"] = max(state["worst"], took)
            span = now - state["since"]
            if span >= 30:
                log.info("page: %.1f ticks/s, tick %.1f ms mean, %.1f ms worst, %d nodes", state["n"] / span,
                         1000 * state["busy"] / state["n"], 1000 * state["worst"], len(nodes))
                state.update(n=0, busy=0.0, worst=0.0, since=now)

        ui.timer(UPDATE_S, tick)
