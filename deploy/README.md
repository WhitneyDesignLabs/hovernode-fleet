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

With the drive on, a machine whose geometry is in `machines/*.json` has bounded moves (Task 12): a straight distance or a
pivot angle for all its wheels together, from the page's Moves panel, and from chat only while the switch "Chat may ask for
moves" on that panel is on (off at every start). Limits: `config/moves.json`; more is refused. Its wheels are never driven one
by one. Each move and its end is in the event record under the machine's name. A route (Task 13) is up to ten such moves one after
another; it ends at the first that does not end done. `systemctl stop` ends a move with an `x` to every wheel. A program that
is killed outright sends nothing (each node stops by its own 1 s rule), and systemd starts it again after 5 s, still with
`--drive` if a drive session was on; no move ever starts by itself.

## Wi-Fi beside Ethernet (Task 11)
The Pi 3B does not notice when its Ethernet cable is pulled (seen with `dwc_otg.speed=1`; not tried without): the network
chip reports no link, the kernel goes on saying "connected", and every answer leaves through the dead port. So Wi-Fi alone
looks broken although it is connected. The cure is to prefer Wi-Fi; Ethernet stays as the second way in:

    sudo raspi-config nonint do_wifi_country US     # your country; the radio is off until one is set
    sudo nmtui                                      # Activate a connection; the password is typed here and nowhere else
    sudo nmcli con mod "<connection>" ipv4.route-metric 50 ipv6.route-metric 50
    sudo nmcli dev reapply wlan0

Undo: the same `con mod` line with `-1` for both numbers, then `reapply`.
Use the name `fleet-brain.local`, not an address: it follows the Pi. A program that looks it up twice within a second gets no
second answer; ask again after a second (`faces/fleet_mcp.py` does).
