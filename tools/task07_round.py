"""Task 7 Part D: what one real plug-in did, from the fleet program's own event log. Run on the Pi:
    python3 task07_round.py <chip> <since unix time>
Prints one JSON line: attach, the node's own boot, input the node got that the program never sent (Linux echo),
dead links, attach errors, and the USB host controller's timeouts since boot. Reads files only."""
import json
import subprocess
import sys

chip, since = sys.argv[1].upper(), float(sys.argv[2])
out = {"chip": chip, "attached": 0, "not_attached": [], "echo": [], "lost": [], "boot": None, "echo_off": None}
with open("/home/pi/fleet-data/fleet-events.jsonl", encoding="utf-8") as f:
    for ln in f:
        r = json.loads(ln)
        if r["chip"].upper() != chip or r["unix"] < since:
            continue
        t = r["text"]
        if t.startswith("attached ("):
            out["attached"] += 1
            out["echo_off"] = "echo already off" in t
        elif t.startswith("not attached"):
            out["not_attached"].append(t[:100])
        elif t.startswith("the node got input"):
            out["echo"].append(t[:120])
        elif t.startswith("link lost") or t.startswith("link error"):
            out["lost"].append(t[:100])
        elif t.startswith("status: boot=") or t.startswith("restarted: "):
            out["boot"] = out["boot"] or t[:60]
j = subprocess.run(["journalctl", "-k", "-b", "-q", "--no-pager", "-g", "Timed out waiting for FSM NP transfer"],
                   capture_output=True, text=True)
out["fsm_timeouts_since_boot"] = len(j.stdout.splitlines())
print(json.dumps(out))
