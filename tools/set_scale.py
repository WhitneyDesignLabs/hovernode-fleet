"""The distance scale of a machine from one measured run (Task 16).
    python tools/set_scale.py --counted 1.998 --tape 1.955 [--file machines/skid4.json] [--write]
counted: metres the wheels say (the move's mean); tape: metres the machine went. The travel in one wheel turn and pivot_track_m change by the
same share: then an angle asks the same counts of the wheels as before, and only distances change. Without --write it only says what it would do.
The fleet program reads the file at its start."""
import argparse
import json
import re
from pathlib import Path

SHARE = 0.05          # more than this is a mistake in the reading, not a scale


def new_numbers(geometry: dict, counted: float, tape: float) -> tuple[float, float]:
    share = abs(tape) / abs(counted)
    if abs(share - 1) > SHARE:
        raise ValueError(f"{share - 1:+.1%} is more than {SHARE:.0%}: measure again")
    return round(geometry["tyre_circumference_m"] * share, 4), round(geometry.get("pivot_track_m", geometry["track_m"]) * share, 4)


def put(text: str, key: str, value: float) -> str:
    """The number of one key in the file's own text: the rest of the file stays as it is."""
    out, n = re.subn(rf'("{key}": )[0-9.]+', rf"\g<1>{value:g}", text)
    if n != 1:
        raise ValueError(f"{key} is not once in the file")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--counted", type=float, required=True)
    ap.add_argument("--tape", type=float, required=True)
    ap.add_argument("--file", type=Path, default=Path(__file__).resolve().parents[1] / "machines" / "skid4.json")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    text = a.file.read_text(encoding="utf-8")
    g = json.loads(text)["geometry"]
    c, t = new_numbers(g, a.counted, a.tape)
    print(f"travel in one wheel turn {g['tyre_circumference_m']:g} -> {c:g} m, pivot track {g['pivot_track_m']:g} -> {t:g} m")
    for name, cc, tt in (("before", g["tyre_circumference_m"], g["pivot_track_m"]), ("after", c, t)):
        print(f"{name}: a quarter turn is {3.14159265 * tt / 4 / cc:.4f} wheel turns ({3.14159265 * tt / 4 * 1000:.0f} mm), 2 m is {2 / cc:.4f} wheel turns")
    if a.write:
        a.file.write_text(put(put(text, "tyre_circumference_m", c), "pivot_track_m", t), encoding="utf-8", newline="")
        print(f"written to {a.file}")


if __name__ == "__main__":
    main()
