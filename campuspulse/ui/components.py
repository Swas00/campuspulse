"""HTML component builders for CampusPulse (rendered through st.html)."""
from __future__ import annotations

import base64
import math
from html import escape

import pandas as pd

from campuspulse.data.reference import Activity
from campuspulse.ui.theme import tone
from campuspulse.core.engine import (Alert, aqi_band, pulse_band, uv_band, verdict, wbgt_band, weather_text)

NIGHT_HEADLINE = {"Prime": "A calm, clear night.", "Good": "A quiet night, mostly easy.", "Fair": "Night air, with a little care.",
                  "Poor": "Keep it short tonight.", "Severe": "Best to stay in tonight."}
LEVEL_COL = {"critical": "#EF5D5D", "warn": "#F29A4A", "info": "#5B9DFF"}
LEVEL_TAG = {"critical": "Critical", "warn": "Watch", "info": "Info"}


def _c(html: str) -> str:
    """Collapse to one line so nothing is mistaken for markdown / code blocks."""
    return tone(" ".join(line.strip() for line in html.splitlines() if line.strip()))


def svg_img(svg: str, style: str = "") -> str:
    """The Streamlit HTML sanitiser strips inline <svg>, but allows <img> with a data URI.
    Each SVG is self-contained (own <style>), so its animations still run."""
    b64 = base64.b64encode(tone(svg.strip()).encode()).decode()
    return f'<img alt="" draggable="false" style="{style}" src="data:image/svg+xml;base64,{b64}"/>'


PULSE_GLYPH = ('<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 26 26" fill="none" stroke="#F2B84B" '
               'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M1.5 14h5l2.6-7.5 4 14 3.1-9.5 1.7 3h6.6"/></svg>')


def section(kicker: str, title: str, desc: str = "") -> str:
    d = f"<p>{desc}</p>" if desc else ""
    return _c(f'<div class="sec"><div class="kicker">{escape(kicker)}</div><h2>{title}</h2>{d}</div>')


def source_chip(source: str) -> str:
    meta = {
        "live": ("#3FD39B", "LIVE DATA"),
        "cached": ("#F2C94C", "CACHED"),
        "simulated": ("#F29A4A", "SIMULATED"),
        "scenario": ("#5B9DFF", "SCENARIO"),
    }[source]
    return _c(f'<span class="chip" style="--c:{meta[0]};color:{meta[0]};border-color:{meta[0]}55">'
              f'<span class="live-dot" style="--c:{meta[0]}"></span>{meta[1]}</span>')


def topbar(campus: str, source: str, view_ts: pd.Timestamp, travelling: bool, scenario_label: str | None) -> str:
    extra = ""
    if scenario_label:
        extra += f'<span class="chip" style="color:#5B9DFF;border-color:#5B9DFF55">WHAT-IF · {escape(scenario_label)}</span>'
    clock = (f'<span class="chip" style="color:var(--gold);border-color:rgba(242,184,75,.4)">VIEWING {view_ts:%a %d %b · %H:%M}</span>'
             if travelling else
             f'<span class="chip mono"><span id="cp-clock">{view_ts:%H:%M:%S}</span>&nbsp;IST</span>')
    return _c(f'''
    <div class="top">
      <div class="brand">
        <div class="mark">{svg_img(PULSE_GLYPH, "width:26px;height:26px")}</div>
        <div><div class="name">Campus<b>Pulse</b></div><div class="sub">Environmental health &amp; activity advisor</div></div>
      </div>
      <div class="right">{extra}<span class="chip">{escape(campus)}</span>{clock}{source_chip(source)}</div>
    </div>''')


CLOCK_JS = """
<script>
(function(){
  if (window.__cpClock) clearInterval(window.__cpClock);
  const doc = window.parent && window.parent.document ? window.parent.document : document;
  function tick(){
    const el = doc.getElementById('cp-clock') || document.getElementById('cp-clock');
    if(!el) return;
    const t = new Date().toLocaleTimeString('en-GB',{timeZone:'Asia/Kolkata',hour12:false});
    el.textContent = t;
  }
  tick(); window.__cpClock = setInterval(tick, 1000);
})();
</script>
"""


def _ecg_path(beats: int = 6, irregular: float = 0.0) -> str:
    w, base = 1000, 36
    seg = w / beats
    d = f"M0 {base}"
    for i in range(beats):
        x0 = i * seg
        amp = 1 + irregular * (0.5 if i % 2 else -0.3)
        d += (f" L{x0 + seg * .30:.1f} {base} Q{x0 + seg * .34:.1f} {base - 7 * amp:.1f} {x0 + seg * .38:.1f} {base}"
              f" L{x0 + seg * .42:.1f} {base + 5:.1f} L{x0 + seg * .46:.1f} {base - 30 * amp:.1f}"
              f" L{x0 + seg * .50:.1f} {base + 18 * amp:.1f} L{x0 + seg * .54:.1f} {base}"
              f" Q{x0 + seg * .66:.1f} {base - 10 * amp:.1f} {x0 + seg * .78:.1f} {base} L{x0 + seg:.1f} {base}")
    return d


def hero(brief: dict, now: pd.Series, now_ts: pd.Timestamp, next3_rain: float, profile_name: str,
         dow_label: str) -> str:
    score = brief["pulse"]
    label, col, head = pulse_band(score)
    if not now.is_day:
        head = NIGHT_HEADLINE[label]
    off = 578.05 * (1 - score / 100)
    ticks = "".join(
        f'<line x1="{110 + 103 * math.cos(a):.2f}" y1="{110 + 103 * math.sin(a):.2f}" '
        f'x2="{110 + (109 if i % 5 else 112) * math.cos(a):.2f}" y2="{110 + (109 if i % 5 else 112) * math.sin(a):.2f}" '
        f'stroke="rgba(160,185,240,{0.34 if i % 5 == 0 else 0.16})" stroke-width="{1.6 if i % 5 == 0 else 1}"/>'
        for i, a in enumerate(math.radians(i * 6 - 90) for i in range(60)))
    # headline: emphasise the last words in the accent colour
    words = head.rstrip(".").split()
    hl = f'{" ".join(words[:-2])} <em>{" ".join(words[-2:])}</em>.'
    aq_label, aq_col = aqi_band(now.aqi)
    uv_l, uv_c = uv_band(now.uv)
    wb_l, wb_c = wbgt_band(brief["wbgt"])
    subs = brief["subs"]
    meters = "".join(
        f'<div class="meter"><div class="row"><span class="label">{n}</span><span class="v">{subs[k]:.0f}</span></div>'
        f'<div class="track"><div class="fill" style="--w:{subs[k]:.0f}%;--c:{pulse_band(subs[k])[1]}"></div></div></div>'
        for n, k in (("Air", "air"), ("Heat", "heat"), ("Sun", "sun"), ("Sky", "sky")))

    def tile(i, lab, val, unit, note, colr):
        return (f'<div class="read" style="--i:{i};--c:{colr}"><div class="label">{lab}</div>'
                f'<div class="val">{val}<small>{unit}</small></div>'
                f'<div class="note"><span class="dot" style="--c:{colr}"></span>{note}</div></div>')

    tiles = "".join([
        tile(0, "Air quality · US AQI", f"{now.aqi:.0f}", "", aq_label, aq_col),
        tile(1, "Feels like", f"{now.feels:.0f}°", "C", f"{wb_l} · WBGT {brief['wbgt']:.0f}", wb_c),
        tile(2, "UV index", f"{now.uv:.0f}", "", uv_l if now.is_day else "Night", uv_c if now.is_day else "#5B9DFF"),
        tile(3, "PM2.5", f"{now.pm25:.0f}", "µg/m³", f"{now.pm25 / 15:.1f}× WHO limit", aq_col),
        tile(4, "Wind", f"{now.wind:.0f}", "km/h", f"gusts {now.gust:.0f}", "#5B9DFF"),
        tile(5, "Rain, next 3 h", f"{next3_rain:.0f}", "%", weather_text(now.wcode), "#5B9DFF" if next3_rain < 40 else "#F29A4A"),
    ])
    beat = 2.2 + 3.6 * (score / 100)  # healthier air/heat -> calmer pulse
    irregular = 0.0 if score >= 65 else (0.5 if score >= 40 else 1.0)
    ring_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-14 -14 248 248"><defs><filter id="g" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
    <style>.arc{{stroke-dasharray:578.05;stroke-dashoffset:578.05;animation:arc 1.9s cubic-bezier(.2,.8,.2,1) .2s forwards}}@keyframes arc{{to{{stroke-dashoffset:{off:.1f}}}}}
    .halo{{transform-origin:110px 110px;animation:breathe 3.4s ease-in-out infinite}}@keyframes breathe{{0%,100%{{opacity:.3;transform:scale(1)}}50%{{opacity:.85;transform:scale(1.05)}}}}</style>
    <circle class="halo" cx="110" cy="110" r="84" fill="none" stroke="{col}" stroke-opacity=".5" stroke-width="1"/>{ticks}
    <circle cx="110" cy="110" r="92" fill="none" stroke="rgba(255,255,255,.07)" stroke-width="10"/>
    <circle class="arc" cx="110" cy="110" r="92" fill="none" stroke="{col}" stroke-width="10" stroke-linecap="round" transform="rotate(-90 110 110)" filter="url(#g)"/></svg>'''
    ecg_path = _ecg_path(6, irregular)
    ecg_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 62" preserveAspectRatio="none"><defs><filter id="g" x="-5%" y="-50%" width="110%" height="200%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
    <style>.run{{stroke-dasharray:90 910;animation:run {beat:.1f}s linear infinite}}@keyframes run{{from{{stroke-dashoffset:90}}to{{stroke-dashoffset:-910}}}}</style>
    <path pathLength="1000" vector-effect="non-scaling-stroke" d="{ecg_path}" fill="none" stroke="{col}" stroke-opacity=".18" stroke-width="1.6"/>
    <path class="run" pathLength="1000" vector-effect="non-scaling-stroke" d="{ecg_path}" fill="none" stroke="{col}" stroke-width="2.4" stroke-linecap="round" filter="url(#g)"/></svg>'''
    return _c(f'''
    <div class="hero" style="--acc:{col};--beat:{beat:.1f}s">
      <div class="ring">
        {svg_img(ring_svg, "width:100%;height:100%")}
        <div class="centre"><div class="tiny">PULSE SCORE</div>
          <div class="big"><span class="count" style="--v:{score:.0f}"></span></div>
          <div class="state">{label}</div></div>
      </div>
      <div>
        <div class="kicker">{dow_label} · {profile_name}</div>
        <h1>{hl}</h1>
        <p class="lede">{escape(brief["text"])}</p>
        <div class="meters">{meters}</div>
      </div>
      <div class="reads">{tiles}</div>
      <div class="ecg">{svg_img(ecg_svg, "width:100%;height:62px;display:block")}</div>
    </div>''')


def ticker(alerts: list[Alert], tips: list[str]) -> str:
    items = []
    for a in alerts:
        col = LEVEL_COL[a.level]
        items.append(f'<span class="it"><span class="dot" style="--c:{col}"></span><b>{escape(a.title)}</b>{escape(a.detail)}</span>')
    for t in tips:
        items.append(f'<span class="it"><span class="dot" style="--c:#F2B84B"></span>{escape(t)}</span>')
    track = "".join(items)
    return _c(f'<div class="ticker"><div class="track">{track}{track}</div></div>')


def alert_cards(alerts: list[Alert]) -> str:
    return "".join(
        _c(f'<div class="alert" style="--c:{LEVEL_COL[a.level]};--i:{i}"><div class="badge">{LEVEL_TAG[a.level]}</div>'
           f'<div><div class="t">{escape(a.title)}</div><div class="d">{escape(a.detail)}</div></div></div>')
        for i, a in enumerate(alerts))


def hours_strip(scored: pd.DataFrame, now_ts: pd.Timestamp, n: int = 18) -> str:
    sl = scored[scored.index >= now_ts].iloc[:n]
    cards = []
    for i, (ts, r) in enumerate(sl.iterrows()):
        col = pulse_band(r.pulse)[1]
        wx = "Rain" if r.rain_prob >= 50 else ("Night" if not r.is_day else "Dry")
        cards.append(
            f'<div class="hr{" now" if i == 0 else ""}" style="--i:{i};--c:{col}"><div class="tm">{"NOW" if i == 0 else f"{ts:%H:%M}"}</div>'
            f'<div class="tp">{r.temp:.0f}°</div><div class="ex">AQI {r.aqi:.0f}<br>UV {r.uv:.0f} · {wx}</div>'
            f'<div class="label" style="margin-top:.35rem;color:{col}">{r.pulse:.0f}</div><div class="bar"></div></div>')
    return _c(f'<div class="hours">{"".join(cards)}</div>')


def activity_rows(rows: list[dict]) -> str:
    out = []
    for i, r in enumerate(rows):
        label, col = verdict(r["score"])
        why = " · ".join(r["why"]) if r["why"] else "No meaningful hazards"
        out.append(
            f'<div class="act" style="--i:{i};--c:{col}"><div><div class="nm">{escape(r["name"])}</div>'
            f'<div class="why">{escape(why)}</div></div><div class="bar"><i style="--w:{r["score"]:.0f}%"></i></div>'
            f'<div class="sc">{r["score"]:.0f} · {label}</div></div>')
    return _c("".join(out))


def verdict_card(act: Activity, score: float, reasons: list[str], when_label: str) -> str:
    label, col = verdict(score)
    circ = 2 * math.pi * 46
    off = circ * (1 - score / 100)
    vring = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -6 124 124"><style>.a{{stroke-dasharray:{circ:.1f};stroke-dashoffset:{circ:.1f};animation:a 1.4s cubic-bezier(.2,.8,.2,1) .1s forwards}}@keyframes a{{to{{stroke-dashoffset:{off:.1f}}}}}</style>
    <circle cx="56" cy="56" r="46" fill="none" stroke="rgba(255,255,255,.08)" stroke-width="8"/>
    <circle class="a" cx="56" cy="56" r="46" fill="none" stroke="{col}" stroke-width="8" stroke-linecap="round" transform="rotate(-90 56 56)"/></svg>'''
    pills = "".join(f'<span class="pill">{escape(r)}</span>' for r in reasons) or '<span class="pill">No hazards flagged</span>'
    return _c(f'''
    <div class="card" style="--c:{col}">
      <div class="verdict">
        <div class="score">{svg_img(vring, "width:100%;height:100%")}
          <div class="n">{score:.0f}</div></div>
        <div><div class="label">{escape(act.name)} · {when_label}</div><h3 style="color:{col}">{label}</h3>{pills}</div>
      </div>
    </div>''')


def dose_card(now: float, best: float, indoor: float) -> str:
    mx = max(now, best, indoor, 0.1)
    def row(lab, v, col):
        return (f'<div style="margin:.5rem 0"><div style="display:flex;justify-content:space-between"><span class="label">{lab}</span>'
                f'<span class="mono" style="font-size:.8rem">{v:.1f} µg</span></div><div class="act" style="display:block;padding:0;border:0;background:none;margin:.3rem 0 0">'
                f'<div class="bar"><i style="--w:{max(v / mx * 100, 3):.0f}%;--c:{col};--i:0"></i></div></div></div>')
    saved = (1 - best / now) * 100 if now > 0 else 0
    note = f"Waiting for the best window cuts your dose by about {saved:.0f}%." if saved >= 5 else "Now is already close to the best window."
    return _c(f'<div class="card">{row("Outdoors, right now", now, "#F29A4A")}{row("Outdoors, best window", best, "#3FD39B")}'
              f'{row("Same effort indoors", indoor, "#5B9DFF")}<div class="prose" style="margin-top:.6rem">{note}</div></div>')


def window_cards(wins: list[dict]) -> str:
    if not wins:
        return '<div class="prose">No suitable window in the forecast range.</div>'
    out = []
    for i, w in enumerate(wins):
        label, col = verdict(w["score"])
        day = w["start"].strftime("%a %d %b")
        out.append(f'<div class="win" style="--c:{col};--i:{i}"><div><div class="w1">{day} · {w["start"]:%H:%M}–{w["end"]:%H:%M}</div>'
                   f'<div class="label" style="margin-top:.15rem">{label}</div></div><div class="w2">{w["score"]:.0f}/100</div></div>')
    return _c("".join(out))


def gear_block(items: list[tuple[str, str]]) -> str:
    return _c("".join(f'<div class="gear"><b>{escape(k)}</b><span>{escape(v)}</span></div>' for k, v in items))


KIND_LABEL = {"outdoor": "Open air", "semi": "Covered", "indoor_ac": "AC indoor", "indoor_nv": "Indoor"}


def zone_cards(states: list[dict]) -> str:
    out = []
    for i, s in enumerate(states):
        z = s["zone"]
        label, col, _ = pulse_band(s["comfort"])
        out.append(
            f'<div class="zone" style="--i:{i};--c:{col}"><div class="zt"><span class="zn">{escape(z.name)}</span>'
            f'<span class="zk">{label} · {s["comfort"]:.0f}</span></div>'
            f'<div class="label" style="margin-top:.15rem">{KIND_LABEL[z.kind]} · {escape(z.blurb)}</div>'
            f'<div class="zs"><span>AQI<b>{s["aqi"]:.0f}</b></span><span>Temp<b>{s["temp"]:.1f}°</b></span>'
            f'<span>WBGT<b>{s["wbgt"]:.0f}</b></span><span>People<b>~{s["people"]:,}</b></span></div>'
            f'<div class="cr"><i style="--w:{s["crowd"]:.0f}%"></i></div></div>')
    return _c("".join(out))


def campus_rows(rows: list[dict], selected: str) -> str:
    out = []
    for i, r in enumerate(rows):
        label, col, _ = pulse_band(r["pulse"])
        out.append(
            f'<div class="camp{" sel" if r["name"] == selected else ""}" style="--i:{i};--c:{col}"><div class="rk">{i + 1}</div>'
            f'<div><div style="font-weight:600">{escape(r["name"])}</div><div class="label" style="margin-top:.15rem">{r["city"]} · {r["source"]}</div></div>'
            f'<div class="m"><b>{r["aqi"]:.0f}</b>AQI</div><div class="m"><b>{r["temp"]:.0f}°C</b>feels {r["feels"]:.0f}°</div>'
            f'<div class="m"><b>{r["pm25"]:.0f}</b>PM2.5 µg/m³</div>'
            f'<div class="chip" style="color:{col};border-color:{col}66;justify-content:center">{r["pulse"]:.0f} {label}</div></div>')
    return _c("".join(out))


def day_cards(days: list[dict]) -> str:
    cols = []
    for i, d in enumerate(days):
        label, col, _ = pulse_band(d["pulse"])
        cols.append(
            f'<div class="card day" style="--i:{i};border-top:2px solid {col}"><div class="label">{d["tag"]}</div>'
            f'<div class="dn">{d["date"]:%a %d %b}</div><div class="dv">Pulse <b style="color:{col}">{d["pulse"]:.0f}</b> · {label}<br>'
            f'AQI {d["aqi_lo"]:.0f}–{d["aqi_hi"]:.0f}<br>{d["t_lo"]:.0f}–{d["t_hi"]:.0f}°C · UV max {d["uv"]:.0f}<br>'
            f'Rain up to {d["rain"]:.0f}%<br>Best hour <b style="color:var(--gold)">{d["best"]:%H:%M}</b></div></div>')
    return _c("".join(cols))


def footer(source_note: str, fetched: pd.Timestamp) -> str:
    return _c(f'<div class="foot"><span>CampusPulse · CHRIST (Deemed to be University) · Smart Dashboard Application</span>'
              f'<span>{escape(source_note)} · fetched {fetched:%H:%M:%S}</span></div>')


def gap_cards(gaps: list[dict]) -> str:
    if not gaps:
        return '<div class="prose">No free periods found in the next three days. Check the days and times in your timetable.</div>'
    out = []
    for i, g in enumerate(gaps):
        label, col = verdict(g["score"])
        sugg = " · ".join(f'{escape(n)} {v:.0f}' for n, v in g["top"])
        out.append(
            f'<div class="win" style="--c:{col};--i:{i};align-items:flex-start"><div>'
            f'<div class="w1">{g["start"]:%a %d %b · %H:%M}–{g["end"]:%H:%M} <span class="mono" style="font-size:.74rem;color:var(--muted)">({g["minutes"]} min)</span></div>'
            f'<div class="label" style="margin:.2rem 0">{escape(g["after"])} → {escape(g["before"])}</div>'
            f'<div style="font-size:.84rem;color:var(--text2)">Try: {sugg}</div>'
            f'<div style="font-size:.84rem;color:var(--text2)">Where: <b style="color:var(--text)">{escape(g["spot"])}</b></div></div>'
            f'<div class="w2">{g["score"]:.0f}<br><span style="font-size:.62rem">{label}</span></div></div>')
    return _c("".join(out))


def html_table(df: pd.DataFrame, height: int = 320) -> str:
    head = "".join(f"<th>{escape(str(c))}</th>" for c in ["time", *df.columns])
    body = "".join("<tr>" + f"<td>{idx:%a %H:%M}</td>" + "".join(f"<td>{v:g}</td>" for v in row) + "</tr>" for idx, row in zip(df.index, df.to_numpy()))
    return _c(f'<div style="max-height:{height}px;overflow:auto;border:1px solid var(--line);border-radius:14px"><table class="tbl">'
              f'<thead style="position:sticky;top:0;background:var(--pop)"><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def wrap_cols(html: str, cols: int) -> str:
    return _c(f'<div style="display:grid;grid-template-columns:repeat({cols},1fr);gap:1rem">{html}</div>')
