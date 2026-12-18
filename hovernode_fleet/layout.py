"""Machine layouts: where each position sits on the page. One small JSON file per machine in `machines/`.

A node says where it is with its `machine` and `position` settings. Nodes with no machine, or a position the
layout does not know, go in an "unplaced" row. No node count is built in.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Layout:
    machine: str
    title: str
    rows: int
    cols: int
    cells: dict[str, tuple[int, int]]   # position -> (row, col); row 0 is the front (top of the page)

    @classmethod
    def load(cls, path: str | Path) -> "Layout":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        cells = {k: (int(v[0]), int(v[1])) for k, v in d["positions"].items()}
        rows = max(r for r, _ in cells.values()) + 1
        cols = max(c for _, c in cells.values()) + 1
        return cls(d["machine"], d.get("title", d["machine"]), rows, cols, cells)


def load_all(folder: str | Path) -> list[Layout]:
    return [Layout.load(p) for p in sorted(Path(folder).glob("*.json"))]


def place(nodes: list[dict], layouts: list[Layout]) -> tuple[dict[str, dict[tuple[int, int], list[dict]]], list[dict]]:
    """Sort nodes into {machine: {(row, col): [nodes]}} and a list of unplaced nodes."""
    by_machine = {lay.machine: lay for lay in layouts}
    placed: dict[str, dict] = {lay.machine: {} for lay in layouts}
    unplaced = []
    for n in nodes:
        lay = by_machine.get(n.get("machine") or "")
        cell = lay.cells.get(n.get("position") or "") if lay else None
        if cell is None:
            unplaced.append(n)
        else:
            placed[lay.machine].setdefault(cell, []).append(n)
    return placed, unplaced
