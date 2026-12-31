"""What the distance sensors see, live, from above: python bench/sensor_view.py, then http://<pi>:8082
(http://<pi>:8082/numbers: only the big numbers, for setting a sensor up by hand)

It only reads the running fleet program's own numbers (/api/fleet/sonar) and changes nothing. The robot is drawn from the chassis' positions.json,
front up. A wedge is as long as the middle value of the last two seconds, to scale, out to 2 m; it shows the present and remembers nothing. A
sensor says how far a thing is, not where in its wedge. The small arrow, top right, is the heading from the phone (Task 23): up is the way the robot
faced when the recording began (with none running: at Start on the phone). It ends by itself after two hours. Another source may be named: sensor_view.py http://..."""
from __future__ import annotations

import json
import statistics
import sys
import threading
import time
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SOURCE, PORT, KEEP_S, END_S = "http://127.0.0.1:8080/api/fleet/sonar", 8082, 2.0, 7200
POSITIONS = Path(__file__).resolve().parents[1] / "chassis" / "chassis-01-skid4-crate" / "positions.json"
NAMES = ("front left", "front centre", "front right", "rear left", "rear centre", "rear right")
rows: deque = deque(maxlen=200)          # (time, mm of the six, fitted, too close)
way: list = [0.0, {}]                    # when, and what the program last said of the heading

STYLE = """<!doctype html><meta name=viewport content="width=device-width"><style>body{font:18px system-ui;margin:14px;background:#111;color:#eee}
.t{border:1px solid #555;border-radius:10px;padding:12px;margin:10px 0}.b{font-size:64px;font-weight:700}.s{color:#bbb}
.steady .b{color:#7fe08a}.jumpy .b{color:#ffc857}.none .b{color:#8ab4ff}.bad .b{color:#ff5a4f}</style>"""
NUMBERS = STYLE + """<title>Sensors, calm</title><div id=o>...</div><script>
async function f(){try{const d=await(await fetch('/d')).json();document.getElementById('o').innerHTML=d.sensors.map(x=>`<div class="t ${x.kind}">${x.name}
<div class=b>${x.big}</div><div class=s>${x.small}</div></div>`).join('')}catch(e){document.getElementById('o').textContent='no data: '+e}setTimeout(f,400)}f()</script>"""

# centimetres, x to the robot's right, y down the screen: the front is up
ABOVE = """<!doctype html><meta name=viewport content="width=device-width"><title>The robot from above</title>
<style>body{margin:0;background:#111;color:#eee;font-family:system-ui;overflow:hidden}svg{width:100vw;height:100vh;display:block}text{fill:#eee;text-anchor:middle}
.steady{--c:#7fe08a}.jumpy{--c:#ffc857}.none{--c:#8ab4ff}.bad{--c:#ff5a4f}.w{fill:var(--c);fill-opacity:.28;stroke:none}.e{fill:none;stroke:var(--c);stroke-width:2.2}
.open{stroke-dasharray:6 5}.n{fill:var(--c);font-size:27px;font-weight:700}.l{font-size:9px;fill:#bbb}.g{stroke:#2c2c2c;stroke-width:.6}.k{font-size:8px;fill:#888}
#unk{fill:#ff5a4f;font-size:15px;font-weight:700}#dead{display:none;fill:#ff5a4f;font-size:30px;font-weight:700}.off #o{opacity:.15}.off #dead{display:block}</style>
<svg id=v viewBox="-190 -262 380 524"><g id=grid></g><g id=o></g><g id=way transform="translate(150 -222)"></g><g id=robot></g><text id=dead y=70>NO DATA</text></svg><script>
const S=SHAPE,FAR=200,HALF=20,rad=Math.PI/180,by=id=>document.getElementById(id);
let g='';for(let x=-150;x<=150;x+=50)g+=`<line class=g x1=${x} x2=${x} y1=-200 y2=200 />`;for(let y=-200;y<=200;y+=50)g+=`<line class=g y1=${y} y2=${y} x1=-190 x2=190 />`;
by('grid').innerHTML=g+'<text class=k x=165 y=-3>one square: 50 cm</text>';
by('robot').innerHTML=S.tyres.map(t=>`<rect x=${t[0]} y=${t[1]} width=${t[2]} height=${t[3]} rx=2.5 fill=#000 stroke=#bbb />`).join('')+
 `<rect x=${-S.crate/2} y=${-S.crate/2} width=${S.crate} height=${S.crate} rx=2 fill=#39424e stroke=#bbb /><path d="M0 -11 L6 0 L-6 0 Z" fill=#eee /><text y=10 style="font-size:7px">FRONT</text>`+
 Object.values(S.at).map(s=>`<circle cx=${s.x} cy=${s.y} r=2.2 fill=#fff />`).join('');
function one(d){const s=S.at[d.name];if(!s)return'';const r=d.kind=='bad'?45:d.cm==null?FAR:Math.min(d.cm,FAR),open=d.kind=='none'||d.cm>FAR,
 p=(a,q)=>[s.x+q*Math.sin(a*rad),s.y-q*Math.cos(a*rad)].map(v=>v.toFixed(1)).join(' '),a=s.dir-HALF,b=s.dir+HALF,
 arc=`M${p(a,r)} A${r} ${r} 0 0 1 ${p(b,r)}`,sides=`M${p(a,r)} L${s.x} ${s.y} L${p(b,r)}`,[x,y]=p(s.dir,222).split(' ').map(Number);
 return`<g class=${d.kind}><path class=w d="M${s.x} ${s.y} L${p(a,r)} A${r} ${r} 0 0 1 ${p(b,r)} Z"/><path class="e ${open?'open':''}" d="${sides}"/>`+(open?'':`<path class=e d="${arc}"/>`)+
 `<text class=n x=${x} y=${y+(s.y<0?4:14)}>${d.word}</text><text class=l x=${x} y=${y+(s.y<0?15:-10)}>${d.name}</text></g>`}
function way(h){const t=h.degrees,a=Math.abs(t);by('way').innerHTML=!h.known?'<text id=unk y=-8>UNKNOWN</text><text class=l y=6>heading</text>':
 `<circle r=17 fill=none stroke=#555 /><path transform="rotate(${-t})" d="M0 -15 L7 10 L0 5 L-7 10 Z" fill=#fff /><text style="font-size:12px;font-weight:700" y=32>${a.toFixed(0)}°${a<.5?'':t>0?' left':' right'}</text>`+
 `<text class=l y=43>since ${h.since=='Start'?'Start':'recording'}</text>`+(h.gaps?`<text class=l y=54 style="fill:#ffc857">${h.gaps} gap${h.gaps>1?'s':''}: may be off</text>`:'')}
let last=0,seen=0;async function f(){try{const c=new AbortController();setTimeout(()=>c.abort(),1500);const d=await(await fetch('/d',{signal:c.signal})).json();seen=Date.now();
 way(d.heading);if(!d.sensors.length)throw 0;by('o').innerHTML=d.sensors.map(one).join('');last=Date.now()}catch(e){}setTimeout(f,300)}f();
setInterval(()=>{const off=Date.now()-last>1500;by('v').classList.toggle('off',off);if(off&&Date.now()-seen>1500)way({known:false})},250)</script>"""


def shape(d: dict) -> dict:
    """The robot in cm from positions.json. The faces of the sensors are level with the tyres there; the crate's length is not in it: drawn square."""
    c, r = d["chassis"], d["chassis"]["tyre_diameter_cm"] / 2
    wide = c["width_over_tyres_cm"] - c["track_cm"]
    tyres = [[side * c["track_cm"] / 2 - wide / 2, end * c["wheelbase_cm"] / 2 - r, wide, 2 * r] for side in (-1, 1) for end in (-1, 1)]
    at = {}
    for name, s in d["sensors"].items():
        front, out = name.startswith("front"), (s["angle_deg"] or 0) * (-1 if name.endswith("left") else 1)
        at[name] = {"x": s["side_cm"], "y": (-1 if front else 1) * c["length_over_tyres_cm"] / 2, "dir": out if front else 180 - out}     # dir: clockwise from straight ahead
    return {"crate": c["crate_width_cm"], "tyres": tyres, "at": at}


def summary(values: list[int], close: bool = False) -> dict:
    """What the last two seconds of one sensor say. `none` is most readings seeing nothing; `steady` is the middle 80 % within 5 cm; `bad` is one
    that does not answer, or that has something nearer than it can measure."""
    seen = sorted(v for v in values if v > 0)
    if not values or values.count(-1) * 2 > len(values):
        return {"kind": "bad", "cm": None, "word": "no answer", "big": "no answer" if values else "no readings", "small": ""}
    if close:
        return {"kind": "bad", "cm": None, "word": "too close", "big": "too close", "small": "something is nearer than it can measure"}
    if len(seen) * 2 < len(values):
        return {"kind": "none", "cm": None, "word": "nothing", "big": "nothing", "small": f"{len(seen)} of {len(values)} readings saw something"}
    low, high, cm = seen[int(len(seen) * 0.1)], seen[int(len(seen) * 0.9)], round(statistics.median(seen) / 10)
    kind = "steady" if high - low <= 50 and len(seen) * 10 >= len(values) * 9 else "jumpy"
    return {"kind": kind, "cm": cm, "word": str(cm), "big": f"{cm} cm",
            "small": f"{kind}: {len(seen)} of {len(values)} readings saw something, most between {low / 10:.0f} and {high / 10:.0f} cm"}


def picture(now: float) -> list:
    new = [r for r in list(rows) if now - r[0] <= KEEP_S]
    return [{"name": NAMES[i], **summary([r[1][i] for r in new], new[-1][3][i])} for i in new[-1][2]] if new else []


def heading(now: float) -> dict:
    """Unknown too when the program has said nothing for a second."""
    return way[1] if way[1].get("known") and now - way[0] <= 1.0 else {"known": False}


def follow(source: str):
    while True:
        try:
            way[:] = [time.monotonic(), json.load(urllib.request.urlopen(source, timeout=1))]
        except (OSError, ValueError):
            time.sleep(1)
        time.sleep(0.2)


def collect(source: str):
    last = None
    while True:
        try:
            d = json.load(urllib.request.urlopen(source, timeout=2))
            if d.get("mm") and d["lines"] != last:
                last = d["lines"]
                rows.append((time.monotonic(), d["mm"], d["fitted"], d["close"]))
        except (OSError, ValueError):
            time.sleep(1)
        time.sleep(0.05)


class Face(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/d":
            body, kind = json.dumps({"sensors": picture(now := time.monotonic()), "heading": heading(now)}).encode(), "application/json"
        elif self.path == "/numbers":
            body, kind = NUMBERS.encode(), "text/html; charset=utf-8"
        else:
            body, kind = ABOVE.replace("SHAPE", json.dumps(shape(json.loads(POSITIONS.read_text(encoding="utf-8"))))).encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    said = sys.argv[1] if len(sys.argv) > 1 else SOURCE
    threading.Thread(target=collect, args=(said,), daemon=True).start()
    threading.Thread(target=follow, args=(said.replace("/sonar", "/heading"),), daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Face)
    threading.Timer(END_S, server.shutdown).start()
    server.serve_forever()
