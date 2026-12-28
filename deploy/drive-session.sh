#!/bin/sh
# NOT NEEDED for driving: the switch "Drive mode" on the page does it without a restart (Task 13). Kept for a bench session that
# must begin with drive mode on: restarts the fleet service with --drive (on) or without it (off).
#   sh deploy/drive-session.sh on|off|show
# The switch lives in /run, so a Pi restart always comes back WITHOUT --drive. But a program that crashed or was killed comes
# back WITH it: turn it off again after use. The page's switch has no such way back.
# RULE before on or off, both restart the service: ENABLE OFF and HANDOVER OFF on the transmitter. The packs may be in.
D=/run/systemd/system/hovernode-fleet.service.d
case "$1" in
  on)  sudo mkdir -p $D && printf '[Service]\nEnvironment=FLEET_EXTRA=--drive\n' | sudo tee $D/drive.conf >/dev/null ;;
  off) sudo rm -f $D/drive.conf ;;
  show) ;;
  *) echo "usage: $0 on|off|show"; exit 2 ;;
esac
[ "$1" = show ] || { sudo systemctl daemon-reload && sudo systemctl restart hovernode-fleet; }
PID=$(systemctl show -p MainPID --value hovernode-fleet)
echo "service $(systemctl is-active hovernode-fleet); switch file $([ -f $D/drive.conf ] && echo present || echo absent)"
for p in $PID $(pgrep -P "$PID"); do tr '\0' ' ' < /proc/$p/cmdline; echo; done
