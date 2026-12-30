# Running hovernode-fleet as a service on the Pi

`hovernode-fleet.service`: real nodes on USB only, page on port 8080, starts at boot, restarts if it fails; logs,
stats and events in `/home/pi/fleet-data/`. `hovernode-fleet-standins.service`: the four stand-ins on port 8081, for
demos, not enabled. Both run from the checkout in `/home/pi/hovernode-fleet` (its `.venv`); update with `git pull`
and `sudo systemctl restart hovernode-fleet`.

Install (once): `sudo cp deploy/hovernode-fleet*.service /etc/systemd/system/ && sudo systemctl daemon-reload`
then `sudo systemctl enable --now hovernode-fleet` (the stand-ins: `sudo systemctl start hovernode-fleet-standins`).

Only one program may hold a node's port: stop the service (`sudo systemctl stop hovernode-fleet`) before a bench
script opens a node, and start it again after.

**Before any restart of the service or the Pi: enable off and handover off on the transmitter, nothing more. The packs stay in, also between tests (Scott, 29 Dec 2026).** With them in, the Pi
draws on the front pack all the time; the foot of the page says how long it has been up on the packs. The Pi of
skid4 runs from the front pack, so the power order is: in, front pack, then rear pack; out, "Shut the Pi down" on the page, then
the rear pack, then the front pack. Still true for a chip that is plugged in, unplugged or flashed by hand: battery plugs out.

Drive mode is off at every start of the program, also after a crash. The switch "Drive mode" at the top of the page turns it on,
without a restart and without SSH, only while every attached wheel is at rest and the handover switch is seen off; it turns it
off at any time, and that ends a running move. Which chips, and the limits: `config/drive.json`. The page has no login: whoever is on the
home network can use the switch. (`deploy/drive-session.sh` is the old way, by a restart; it is not needed any more.)

In drive mode a machine whose geometry is in `machines/*.json` has bounded moves (Task 12): a straight distance or a
pivot angle for all its wheels together, from the page's Moves panel, and from chat only while the switch "Chat may ask for
moves" on that panel is on (off at every start). Limits: `config/moves.json`; more is refused. Its wheels are never driven one
by one. A latched fault on any wheel ends the move or route for all four, and nothing starts until it is cleared (enable off and
on; this program never sends `clear`). Each move and its end is in the event record under the machine's name. A route (Task 13) is up to ten such moves one after
another; it ends at the first that does not end done. `systemctl stop` ends a move with an `x` to every wheel. A program that
is killed outright sends nothing (each node stops by its own 1 s rule), and systemd starts it again after 5 s with drive mode
off; no move ever starts by itself.

A straight move keeps its four wheels in step. A pivot does not (Task 15): all four are told one speed, as the radio does it, and how
far the robot has turned is read from the wheels and with the track that `machines/*.json` names (`pivot_wheels`, `pivot_track_m`).

Every drive is recorded by itself, by radio or by the Pi: from enable on to 3 s after enable off, in `recordings/` with a name that
ends in `_auto`, with the limits of the Record button (2 h, 100 MB, not with less than 1 GB free). Nothing deletes old files.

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

## A new card (done 30 Dec 2026, about 40 minutes)
1. **Raspberry Pi Imager:** Raspberry Pi 3, Raspberry Pi OS Lite (64-bit); hostname `fleet-brain`, user `pi`, your Wi-Fi, SSH with the PC's
   public key only. The Wi-Fi password is typed there and nowhere else.
2. **On the small `bootfs` partition, before the first start** (whole adapter out and in again first, or Windows shows the old card):
   - `cmdline.txt`, one line: take out `console=serial0,115200`, add `dwc_otg.speed=1` at the end
   - `config.txt`, at the end under `[all]`: `enable_uart=1`
   - `user-data`: `sudo: "ALL=(ALL) NOPASSWD:ALL"` for the user
3. **First start** on shore power, a few minutes. On the PC: `ssh-keygen -R fleet-brain`, then log in.
4. **On the Pi:** `sudo apt-get install git python3-venv`; clone this repo to `/home/pi/hovernode-fleet`; `python3 -m venv .venv`;
   `.venv/bin/pip install -r requirements.txt` (about 3 minutes in all).
5. Both `deploy/60-*.rules` to `/etc/udev/rules.d/`, the service as above, Wi-Fi first as above.
