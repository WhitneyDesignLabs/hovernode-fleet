# on the Pi: t8round.sh <chip> <label>   reads the mark, waits up to 20 s for the chip to attach, records one row, sets a new mark
chip=$1; label=$2; d=/home/pi/fleet-data/task08
since=$(cat $d/round_start)
for i in $(seq 1 20); do
  r=$(python3 /home/pi/task07_round.py "$chip" "$since"); echo "$r" | grep -q '"attached": [1-9]' && break; sleep 1
done
sleep 3; r=$(python3 /home/pi/task07_round.py "$chip" "$since")
usb=$(curl -s http://127.0.0.1:8080/api/fleet/usb_ports | python3 -c "import json,sys; print(json.load(sys.stdin)['text'])")
live=$(echo "$usb" | grep -c "program: attached as .*, live")
warn=$(echo "$usb" | grep -c -E "FAILING|DISAGREE")
klines=$(journalctl -k -q --no-pager --since "@$since" | grep -v -c -E "new full-speed|New USB device|Product:|Manufacturer:|SerialNumber:|cdc_acm .*ttyACM|USB disconnect|New USB device strings")
kerr=$(journalctl -k -q --no-pager --since "@$since" | grep -c -i -E "error|timed out|halt|over-current|unable|not accepting")
pw=$(vcgencmd get_throttled | cut -d= -f2)
python3 - "$label" "$r" "$live" "$warn" "$kerr" "$pw" <<'PY' | tee -a $d/rounds.jsonl
import json,sys
lab,r,live,warn,kerr,pw=sys.argv[1:]
r=json.loads(r); r.update(round=lab, live=int(live), usb_warn=int(warn), kernel_errors=int(kerr), power=pw, echo=len(r["echo"]))
print(json.dumps(r))
PY
journalctl -k -q --no-pager --since "@$since" -o short-precise > $d/kernel_round_$label.txt
date +%s > $d/round_start
