# Adds the "hovernode-fleet" MCP server (faces/fleet_mcp.py) to the Claude desktop (Store build) config.
# Copied from CNC-fusion-bridge/handoff/register_x1_mcp.py (same config search, backup, keep every other server).
# Run ONLY with the Claude desktop app fully quit (tray icon -> Quit). Keeps every other server; backs up first.
#   python register_fleet_mcp.py [--config <path>] [--which] [--url http://fleet-brain.local:8080]
# Prints server names only, never their settings (another server's entry may hold a token).
import json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.normpath(os.path.join(HERE, "..", "faces", "fleet_mcp.py"))
PYTHON = sys.executable          # the interpreter running this script (the .bat calls C:\Python314\python.exe)
NAME = "hovernode-fleet"
URL = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else "http://fleet-brain.local:8080"

if "--config" in sys.argv:
    path = sys.argv[sys.argv.index("--config") + 1]
else:
    import glob
    local, appdata = os.environ["LOCALAPPDATA"], os.environ["APPDATA"]
    # The Store-build app keeps its live config in %LOCALAPPDATA%\Claude-Data\claude_<id>\ (see register_x1_mcp.py)
    candidates = sorted(glob.glob(os.path.join(local, r"Claude-Data\claude_*\claude_desktop_config.json"))) + [
        os.path.join(local, r"Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json"),
        os.path.join(appdata, r"Claude\claude_desktop_config.json"),
    ]

    def n_servers(p):
        try:
            with open(p, "r", encoding="utf-8-sig") as f:
                return len(json.load(f).get("mcpServers") or {})
        except Exception:  # noqa: BLE001
            return -1
    for c in candidates:
        print(("exists, %d servers" % n_servers(c)) if os.path.isfile(c) else "missing", c)
    existing = [p for p in candidates if os.path.isfile(p)]
    if not existing:
        sys.exit("FAILED: config not found")
    path = max(existing, key=n_servers)        # the live one carries the most servers
print("Config:", path)
if "--which" in sys.argv:
    sys.exit(0)
print("Server:", SERVER, "(exists)" if os.path.isfile(SERVER) else "(MISSING!)")
print("Python:", PYTHON)
print("Fleet URL:", URL)
if not os.path.isfile(SERVER):
    sys.exit("FAILED: fleet_mcp.py not found")
chk = subprocess.run([PYTHON, "-c", "import mcp.server.mcpserver; print('deps ok')"], capture_output=True, text=True)
print(chk.stdout.strip() or chk.stderr.strip())
if chk.returncode:
    sys.exit("FAILED: this Python lacks the MCP SDK -- ask before installing: python -m pip install --user mcp")

with open(path, "r", encoding="utf-8-sig") as f:
    cfg = json.load(f)
servers = cfg.setdefault("mcpServers", {})
entry = {"command": PYTHON, "args": [SERVER, "--url", URL]}
if servers.get(NAME) == entry:
    print(f"OK: {NAME} entry already present - nothing changed.")
else:
    bak = path + ".bak-" + time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, bak)
    print("Backup:", bak)
    servers[NAME] = entry
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:   # no BOM
        json.dump(cfg, f, indent=2)
    with open(tmp, "r", encoding="utf-8") as f:
        json.load(f)                                            # verify it parses
    os.replace(tmp, path)
    print(f"OK: {NAME} entry added:", json.dumps(entry))
print("Servers now:", ", ".join(servers.keys()))
