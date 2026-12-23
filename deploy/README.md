# Running hovernode-fleet as a service on the Pi

`hovernode-fleet.service`: real nodes on USB only, page on port 8080, starts at boot, restarts if it fails; logs,
stats and events in `/home/pi/fleet-data/`. `hovernode-fleet-standins.service`: the four stand-ins on port 8081, for
demos, not enabled. Both run from the checkout in `/home/pi/hovernode-fleet` (its `.venv`); update with `git pull`
and `sudo systemctl restart hovernode-fleet`.

Install (once): `sudo cp deploy/hovernode-fleet*.service /etc/systemd/system/ && sudo systemctl daemon-reload`
then `sudo systemctl enable --now hovernode-fleet` (the stand-ins: `sudo systemctl start hovernode-fleet-standins`).

Only one program may hold a node's port: stop the service (`sudo systemctl stop hovernode-fleet`) before a bench
script opens a node, and start it again after.

Brain drive (Task 9, bench only) is off in the service. `sh deploy/drive-session.sh on` restarts the service with
`--drive`, `off` restarts it without; the switch lives in `/run`, so a Pi restart always comes back without it. Which
chips, and the limit: `config/drive.json`. **Every battery plug out, and the transmitter's handover switch off, before
`on`, `off`, or any other restart of the service or the Pi.**
