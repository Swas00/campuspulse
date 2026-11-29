"""Plotly figures, all styled to the CampusPulse night-observatory look."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from campuspulse.data.reference import ACTIVITIES
from campuspulse.core.engine import AQI_BANDS, POLLUTANT_LABEL, WHO, aqi_band, pulse_band

FONT = dict(family="Instrument Sans, system-ui, sans-serif", color="#9AA7C4", size=12)
MONO = "JetBrains Mono, ui-monospace, monospace"
GRID = "rgba(130,160,220,0.09)"
GOLD, SKY, JADE, CORAL, AMBER = "#F2B84B", "#5B9DFF", "#3FD39B", "#EF5D5D", "#F29A4A"
CONFIG = {"displayModeBar": False, "responsive": True}


def _base(fig: go.Figure, height: int, margin=(10, 10, 10, 10)) -> go.Figure:
    l, t, r, b = margin
    fig.update_layout(height=height, margin=dict(l=l, t=t, r=r, b=b), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=FONT, hoverlabel=dict(bgcolor="#0E1628", bordercolor="#2a3a5e",
                                                                                  font=dict(family=MONO, size=12, color="#E8ECF5")),
                      legend=dict(orientation="h", y=1.08, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=11)))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(130,160,220,.2)", tickfont=dict(family=MONO, size=10))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(family=MONO, size=10))
    return fig


def _now_marker(fig, now_ts, rows=None):
    fig.add_vline(x=now_ts, line=dict(color=GOLD, width=1.4, dash="dot"), row="all" if rows else None, col="all" if rows else None)


def timeline(scored: pd.DataFrame, now_ts: pd.Timestamp, hours_back: int = 18, hours_fwd: int = 54) -> go.Figure:
    d = scored[(scored.index >= now_ts - pd.Timedelta(hours=hours_back)) & (scored.index <= now_ts + pd.Timedelta(hours=hours_fwd))]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.42, 0.34, 0.24])
    # AQI bands
    lo = 0
    for hi, label, col in AQI_BANDS[:4]:
        fig.add_hrect(y0=lo, y1=hi, fillcolor=col, opacity=0.055, line_width=0, row=1, col=1)
        lo = hi
    cols = [aqi_band(v)[1] for v in d.aqi]
    fig.add_trace(go.Scatter(x=d.index, y=d.aqi, mode="lines", line=dict(color="#C9D5F2", width=2.2, shape="spline", smoothing=0.6),
                             fill="tozeroy", fillcolor="rgba(91,157,255,.10)", name="US AQI",
                             hovertemplate="%{x|%a %H:%M}<br>AQI %{y:.0f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=d.aqi, mode="markers", marker=dict(size=6, color=cols, line=dict(width=0)), showlegend=False,
                             hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=d.temp, mode="lines", name="Temp °C", line=dict(color=GOLD, width=2.2, shape="spline"),
                             hovertemplate="%{x|%a %H:%M}<br>%{y:.1f} °C<extra></extra>"), row=2, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=d.wbgt, mode="lines", name="Heat stress (WBGT)", line=dict(color=CORAL, width=1.6, dash="dash", shape="spline"),
                             hovertemplate="%{x|%a %H:%M}<br>WBGT %{y:.1f}<extra></extra>"), row=2, col=1)
    fig.add_trace(go.Bar(x=d.index, y=d.uv, name="UV index", marker=dict(color=AMBER, opacity=0.85), width=3.0e6,
                         hovertemplate="%{x|%a %H:%M}<br>UV %{y:.1f}<extra></extra>"), row=3, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=d.rain_prob / 10, mode="lines", name="Rain chance ÷10", line=dict(color=SKY, width=1.6, shape="hv"),
                             customdata=d.rain_prob, hovertemplate="%{x|%a %H:%M}<br>Rain %{customdata:.0f}%<extra></extra>"), row=3, col=1)
    fig.add_vrect(x0=d.index.min(), x1=now_ts, fillcolor="rgba(255,255,255,.025)", line_width=0)
    fig.add_vline(x=now_ts, line=dict(color=GOLD, width=1.4, dash="dot"))
    fig.add_annotation(x=now_ts, y=1.0, yref="paper", text="NOW", showarrow=False, yanchor="bottom",
                       font=dict(family=MONO, size=10, color=GOLD))
    _base(fig, 520, (54, 24, 10, 10))
    fig.update_yaxes(title_text="AQI", row=1, col=1, title_font=dict(size=10, family=MONO), rangemode="tozero")
    fig.update_yaxes(title_text="°C", row=2, col=1, title_font=dict(size=10, family=MONO))
    fig.update_yaxes(title_text="UV / rain", row=3, col=1, title_font=dict(size=10, family=MONO), rangemode="tozero")
    fig.update_xaxes(tickformat="%H:%M\n%a", row=3, col=1)
    fig.update_layout(hovermode="x unified", bargap=0.1)
    return fig


def pollutant_bars(now: pd.Series) -> go.Figure:
    keys = ["pm25", "pm10", "no2", "so2", "o3", "co"]
    vals = [float(now[k]) for k in keys]
    pct = [v / WHO[k] * 100 for k, v in zip(keys, vals)]
    cols = [JADE if p <= 100 else (AMBER if p <= 200 else CORAL) for p in pct]
    labels = [POLLUTANT_LABEL[k] for k in keys]
    fig = go.Figure(go.Bar(y=labels, x=pct, orientation="h", marker=dict(color=cols, line=dict(width=0)),
                           text=[f"{v:,.0f} µg/m³" for v in vals], textposition="outside", cliponaxis=False,
                           textfont=dict(family=MONO, size=11, color="#C9D5F2"),
                           hovertemplate="%{y}: %{x:.0f}% of WHO guideline<extra></extra>"))
    fig.add_vline(x=100, line=dict(color=GOLD, width=1.4, dash="dot"))
    fig.add_annotation(x=100, y=1.04, yref="paper", text="WHO GUIDELINE", showarrow=False, font=dict(family=MONO, size=9, color=GOLD))
    _base(fig, 330, (62, 24, 96, 10))
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(family=MONO, size=11, color="#C9D5F2"))
    fig.update_xaxes(title_text="% of WHO guideline value", title_font=dict(size=10, family=MONO), range=[0, max(160, max(pct) * 1.1)])
    fig.update_layout(bargap=0.42)
    return fig


def pulse_strip(scored: pd.DataFrame, now_ts: pd.Timestamp) -> go.Figure:
    d = scored[scored.index >= now_ts - pd.Timedelta(hours=6)]
    cols = [pulse_band(v)[1] for v in d.pulse]
    fig = go.Figure(go.Bar(x=d.index, y=d.pulse, marker=dict(color=cols, opacity=0.92), width=3.3e6,
                           hovertemplate="%{x|%a %d %b %H:%M}<br>Pulse %{y:.0f}<extra></extra>"))
    for y, lab in ((80, "Prime"), (50, "Fair")):
        fig.add_hline(y=y, line=dict(color="rgba(255,255,255,.14)", width=1, dash="dot"), annotation_text=lab,
                      annotation_font=dict(family=MONO, size=9, color="#6D7A99"), annotation_position="top left")
    fig.add_vline(x=now_ts, line=dict(color=GOLD, width=1.4, dash="dot"))
    _base(fig, 250, (46, 10, 10, 10))
    fig.update_yaxes(range=[0, 100], title_text="Pulse", title_font=dict(size=10, family=MONO))
    fig.update_xaxes(tickformat="%a %H:%M", nticks=10)
    fig.update_layout(bargap=0.05)
    return fig


def diurnal_overlay(scored: pd.DataFrame, now_ts: pd.Timestamp, metric: str = "aqi") -> go.Figure:
    fig = go.Figure()
    palette = ["#5F6B87", GOLD, SKY, JADE, "#C45BD8"]
    for i, (day, g) in enumerate(scored.groupby(scored.index.date)):
        if len(g) < 20:
            continue
        rel = (pd.Timestamp(day).date() - now_ts.date()).days
        name = {-1: "Yesterday", 0: "Today", 1: "Tomorrow"}.get(rel, f"{pd.Timestamp(day):%a %d}")
        fig.add_trace(go.Scatter(x=g.index.hour, y=g[metric], mode="lines", name=name,
                                 line=dict(color=palette[min(rel + 1, 4)] if rel >= -1 else palette[0], width=3 if rel == 0 else 1.8,
                                           shape="spline", smoothing=0.7, dash="dot" if rel < 0 else "solid"),
                                 hovertemplate=f"{name} %{{x}}:00<br>%{{y:.0f}}<extra></extra>"))
    _base(fig, 330, (46, 24, 10, 10))
    fig.update_xaxes(title_text="Hour of day (IST)", title_font=dict(size=10, family=MONO), dtick=3)
    fig.update_yaxes(title_text={"aqi": "US AQI", "temp": "°C", "pulse": "Pulse"}.get(metric, metric), title_font=dict(size=10, family=MONO))
    fig.update_layout(hovermode="x unified")
    return fig


def activity_heatmap(scores: pd.DataFrame, now_ts: pd.Timestamp, hours: int = 48) -> go.Figure:
    s = scores[(scores.index >= now_ts) & (scores.index < now_ts + pd.Timedelta(hours=hours))]
    names = [ACTIVITIES[k].name for k in s.columns]
    # hex values nudged by one digit so the light-theme colour swap leaves the heatmap bright
    colorscale = [[0, "#7A2E3B"], [0.28, "#EF5D5E"], [0.45, "#F29A4B"], [0.62, "#F2C94D"], [0.8, "#6FD58B"], [1, "#3FD39C"]]
    fig = go.Figure(go.Heatmap(z=s.T.values, x=s.index, y=names, zmin=0, zmax=100, colorscale=colorscale, xgap=2, ygap=2,
                               colorbar=dict(title=dict(text="Fit", font=dict(family=MONO, size=10)), thickness=10, len=0.8, tickfont=dict(family=MONO, size=9)),
                               hovertemplate="%{y}<br>%{x|%a %H:%M}<br>Suitability %{z:.0f}<extra></extra>"))
    _base(fig, 430, (190, 10, 10, 10))
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=11, color="#C9D5F2"))
    fig.update_xaxes(tickformat="%a %H:%M", nticks=12, showgrid=False)
    return fig


def campus_map(states: list[dict], center: tuple[float, float], zoom: float = 16.7, offsets=None) -> go.Figure:
    lat0, lon0 = center
    lats, lons, text, cols, sizes, names = [], [], [], [], [], []
    for s in states:
        z = s["zone"]
        lat = lat0 + z.dy / 111_320.0
        lon = lon0 + z.dx / (111_320.0 * np.cos(np.radians(lat0)))
        lats.append(lat)
        lons.append(lon)
        label, col, _ = pulse_band(s["comfort"])
        cols.append(col)
        sizes.append(18 + s["crowd"] * 0.34)
        names.append(z.name)
        text.append(f"<b>{z.name}</b><br>Comfort {s['comfort']:.0f} · {label}<br>AQI {s['aqi']:.0f} · {s['temp']:.1f}°C<br>~{s['people']:,} people (modelled)")
    fig = go.Figure()
    fig.add_trace(go.Scattermap(lat=lats, lon=lons, mode="markers", marker=dict(size=[x * 1.9 for x in sizes], color=cols, opacity=0.18), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scattermap(lat=lats, lon=lons, mode="markers+text", marker=dict(size=sizes, color=cols, opacity=0.95),
                                text=[n.split(" &")[0] for n in names], textposition="top center",
                                textfont=dict(size=11, color="#E8ECF5"), hovertext=text, hoverinfo="text", showlegend=False))
    fig.update_layout(map=dict(style="carto-darkmatter", center=dict(lat=lat0, lon=lon0), zoom=zoom))
    _base(fig, 560, (0, 0, 0, 0))
    return fig


def campus_compare(rows: list[dict]) -> go.Figure:
    rows = sorted(rows, key=lambda r: r["aqi"])
    names = [r["short"] for r in rows]
    fig = go.Figure(go.Bar(x=names, y=[r["aqi"] for r in rows], marker=dict(color=[aqi_band(r["aqi"])[1] for r in rows]),
                           text=[f"{r['aqi']:.0f}" for r in rows], textposition="outside", textfont=dict(family=MONO, size=12, color="#E8ECF5"),
                           hovertemplate="%{x}<br>AQI %{y:.0f}<extra></extra>"))
    _base(fig, 340, (46, 20, 10, 42))
    fig.update_xaxes(tickfont=dict(family=MONO, size=11, color="#9AA7C4"), automargin=True)
    fig.update_yaxes(title_text="US AQI now", title_font=dict(size=10, family=MONO), rangemode="tozero")
    fig.update_layout(bargap=0.45)
    return fig


def event_blocks(scores: pd.Series, now_ts: pd.Timestamp, hours: int = 72) -> go.Figure:
    s = scores[(scores.index >= now_ts) & (scores.index < now_ts + pd.Timedelta(hours=hours))]
    cols = [pulse_band(v)[1] for v in s]
    fig = go.Figure(go.Bar(x=s.index, y=s.values, marker=dict(color=cols), width=3.3e6,
                           hovertemplate="%{x|%a %d %b %H:%M}<br>Fit %{y:.0f}<extra></extra>"))
    fig.add_hline(y=62, line=dict(color=GOLD, width=1, dash="dot"), annotation_text="GO threshold",
                  annotation_font=dict(family=MONO, size=9, color=GOLD), annotation_position="bottom right")
    _base(fig, 260, (46, 10, 10, 10))
    fig.update_yaxes(range=[0, 100])
    fig.update_xaxes(tickformat="%a %H:%M", nticks=10)
    return fig
