"""Self-contained SVG and HTML output for Motion Bench. No remote assets."""
from html import escape
import json
from math import ceil

LEFT, TOP, WIDTH, HEIGHT = 100, 126, 824, 198


def scale(rows):
    lo = min(r.position for r in rows)
    hi = max(r.position for r in rows)
    if hi == lo:
        lo, hi = lo-1, hi+1
    return lo, hi


def trace_indices(rows):
    """Keep local extremes on long traces without discarding data from the CSV."""
    stride = ceil(len(rows) / WIDTH)
    keep = {0, len(rows)-1}
    for i in range(0, len(rows), stride):
        chunk = range(i, min(i+stride, len(rows)))
        for pick in (min, max):
            keep.add(pick(chunk, key=lambda j: rows[j].position))
    return sorted(keep)


def chart(rows, info):
    lo, hi = scale(rows)
    title = escape(info["title"])
    legend = escape("   ·   ".join(info["labels"]))
    unit = info["unit"]
    duration = info["seconds"]
    parts = [f"""<svg width="960" height="390" viewBox="0 0 960 390" xmlns="http://www.w3.org/2000/svg" role="img">
<title>{title} · Position in {unit} over {duration} seconds</title>
<rect width="960" height="390" rx="14" fill="#102832"/>
<g font-family="DejaVu Sans, sans-serif" fill="#f5f6ec">
<text x="38" y="52" font-size="30" font-weight="bold">{title}</text>
<text x="924" y="46" text-anchor="end" fill="#c2f36b" font-size="14" letter-spacing="2">MOTION / BENCH</text>
<text x="38" y="86" font-size="16" fill="#c6d9dd">{legend}</text>
<g font-family="DejaVu Sans Mono, monospace" font-size="14" fill="#aec8cc">
<text x="36" y="115">{unit}</text>"""]
    for i in range(5):
        y = TOP+HEIGHT*i/4
        val = hi-(hi-lo)*i/4
        if abs(val) < 1e-12:
            val = 0
        parts.append(f'<path d="M{LEFT} {y}h{WIDTH}" stroke="#395059"/>')
        parts.append(f'<text x="88" y="{y+5}" text-anchor="end">{val:.4g}</text>')
    for i in range(7):
        x = LEFT+WIDTH*i/6
        parts.append(f'<path d="M{x} {TOP}v{HEIGHT}" stroke="#314a53"/>')
        parts.append(f'<text x="{x}" y="353" text-anchor="middle">{duration*i/6:.3g}</text>')
    if lo < 0 < hi:
        parts.append(f'<path d="M{LEFT} {TOP+HEIGHT*hi/(hi-lo)}h{WIDTH}" stroke="#afc2c6" stroke-dasharray="5 5"/>')
    parts.append('<text x="512" y="377" text-anchor="middle">Time (s)</text></g>')
    path = " ".join(f"{LEFT+WIDTH*rows[i].time/duration:.2f},{TOP+HEIGHT*(hi-rows[i].position)/(hi-lo):.2f}"
                    for i in trace_indices(rows))
    parts.append(f'<polyline fill="none" stroke="#c2f36b" stroke-width="3" stroke-linejoin="round" points="{path}"/>')
    return "\n".join(parts + ["</g></svg>", ""])


def player(rows, info, svg):
    lo, hi = scale(rows)
    points = [[round(r.position, 10), round(r.velocity, 10)] for r in rows]
    # All data is numeric or internal model metadata. Escape script delimiters as well.
    data = json.dumps([info, points, lo, hi], separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    marker = '<g id="pointer"><path d="M0 126v198" stroke="#ffb674" stroke-width="1.5"/>' \
             '<circle id="dot" r="6" fill="#ffb674" stroke="#102832" stroke-width="2"/></g>'
    return (PAGE.replace("{{CHART}}", svg.replace("</svg>", marker + "</svg>"))
            .replace("{{MAX}}", str(len(rows)-1)).replace("{{DATA}}", data)
            .replace("{{TITLE}}", escape(info["title"])))


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{TITLE}} · Motion Bench</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1020px;padding:clamp(12px,3vw,30px);
font:16px/1.5 system-ui,sans-serif;background:#f2f2e9;color:#102832}
header,section,.controls{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
header{justify-content:space-between;margin:0 0 18px}strong{font-size:24px;letter-spacing:-1px}
small{color:#43606b}svg{display:block;width:100%;height:auto}
section{margin:18px 0}#machine{background:#fff;border-radius:14px;flex:1 1 52%;min-width:0}
dl{flex:1 1 230px;margin:0;display:grid;gap:5px}
dl div{display:flex;align-items:baseline;justify-content:space-between;border-bottom:1px solid #ced9d6;padding:10px 2px}
dd{font:600 clamp(15px,2vw,20px) monospace;margin-left:6px}button,select{font:inherit;border:1px solid #9bafae;
background:#fff;color:#102832;padding:10px 15px;border-radius:9px}button{background:#102832;color:white;
min-width:98px;cursor:pointer}input{accent-color:#176567;flex:1 1 120px;height:32px;min-width:0}
@media(max-width:560px){.controls{gap:9px}input{flex-basis:100%;order:-1}select{margin-left:auto}#machine{flex-basis:100%}}
</style></head><body>
<header><strong>Motion Bench</strong><small>Sample replay &nbsp; / &nbsp; Offline</small></header>
{{CHART}}
<section><svg id="machine" role="img" aria-label="{{TITLE}} schematic" viewBox="0 0 480 224">
<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path id="guide" stroke="#b7c9c8" stroke-width="2" stroke-dasharray="5 5"/>
<path id="link" stroke="#1a5265" stroke-width="5"/>
<circle id="pivot" r="6" fill="#1a5265"/>
<circle id="mass" r="13" fill="#ed8347" stroke="#102832" stroke-width="3"/>
</g></svg>
<dl><div><dt>Time</dt><dd id="t"></dd></div><div><dt>Position</dt><dd id="x"></dd></div>
<div><dt>Velocity</dt><dd id="v"></dd></div></dl></section>
<div class="controls"><button id="play">Play</button><button id="reset">Reset</button>
<input id="seek" type="range" min="0" max="{{MAX}}" value="0" aria-label="Time sample">
<select id="speed" aria-label="Playback rate"><option value=".25">0.25×</option>
<option value=".5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select></div>
<p><small>Drag the timeline to inspect a sample. The schematic uses a fitted scale. Use samples.csv for the full numeric trace.</small></p>
<script>
"use strict";
const [config, frames, low, high] = {{DATA}};
const el = id => document.getElementById(id);
const p = config.values, unit = config.unit, last = frames.length - 1;
function point(id, x, y) {
  el(id).setAttribute("cx", x);
  el(id).setAttribute("cy", y);
}
function show(i) {
  const [pos, vel] = frames[i], t = i / config.rate;
  el("seek").value = i;
  el("t").textContent = t.toFixed(3) + " s";
  el("x").textContent = Number(pos.toPrecision(6)) + " " + unit;
  el("v").textContent = Number(vel.toPrecision(6)) + " " + unit + "/s";
  el("pointer").setAttribute("transform", "translate(" + (100+824*i/last) + " 0)");
  el("dot").setAttribute("cy", 126+198*(high-pos)/(high-low));
  let x, y, guide, link;
  if (config.model === "spring") {
    x = 276 + 148*pos/Math.abs(p.start); y = 112;
    link = "M46 112 H60";
    for (let k=1;k<=16;k++) link += " L" + (60+(x-82)*k/17) + " " + (k%2?83:141);
    link += " L"+(x-22)+" 112 H"+x;
    guide = "M46 58V166 M276 44V180 M38 112H448";
    point("pivot",46,112);
  } else if (config.model === "pendulum") {
    const a = pos*Math.PI/180, wide = Math.abs(p.angle)>65;
    const y0 = wide?112:30, len = wide?88:158;
    x = 240+len*Math.sin(a); y = y0+len*Math.cos(a);
    guide = "M240 14V208"; link = "M240 "+y0+" L"+x+" "+y;
    point("pivot",240,y0);
  } else {
    const a = 2*Math.PI*p.rpm*t/60;
    const ratio = Math.min(88/p.radius, 335/(p.rod+p.radius));
    const r = p.radius*ratio;
    const jointX = 110+r*Math.cos(a), jointY = 112-r*Math.sin(a);
    x = 110+pos*ratio; y = 112;
    guide = "M20 112H460 M"+(110-r)+" 112a"+r+" "+r+" 0 1 0 "+2*r+" 0a"+r+" "+r+" 0 1 0 "+(-2*r)+" 0";
    link = "M110 112 L"+jointX+" "+jointY+" L"+x+" 112";
    point("pivot",jointX,jointY);
  }
  el("guide").setAttribute("d",guide);
  el("link").setAttribute("d",link);
  point("mass",x,y);
}
let frameId=null, previous=0, cursor=0;
function stop() {
  if (frameId !== null) cancelAnimationFrame(frameId);
  frameId=null;
  el("play").textContent="Play";
}
function tick(now) {
  cursor = Math.min(last, cursor + Math.max(0, now-previous)*config.rate*Number(el("speed").value)/1000);
  previous = now;
  show(Math.floor(cursor));
  if (cursor >= last) stop();
  else frameId=requestAnimationFrame(tick);
}
el("play").onclick=()=>{
  if (frameId !== null) return stop();
  if (cursor>=last) cursor=0;
  previous=performance.now();
  el("play").textContent="Pause";
  frameId=requestAnimationFrame(tick);
};
el("reset").onclick=()=>{stop();cursor=0;show(0)};
el("seek").oninput=()=>{stop();cursor=Number(el("seek").value);show(cursor)};
show(0);
</script></body></html>
"""
