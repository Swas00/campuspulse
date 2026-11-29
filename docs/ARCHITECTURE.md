# Architecture

## Data flow

```
Open-Meteo forecast API ─┐
                          ├─> data/live.py ──> CampusData (hourly DataFrame + current block + source)
Open-Meteo air-quality ──┘        │
                                  ├─ in-memory TTL cache (5 min live, 45 s after a failure)
                                  ├─ disk copy in .cache/ (used when offline)
                                  └─ simulation (last resort, labelled SIMULATED)

CampusData ─> core/engine.py ─> scores, alerts, windows, zones ─> ui/components.py + ui/charts.py ─> dashboard.py
```

`dashboard.render_dashboard` runs inside `st.fragment(run_every=300)`, so the page refreshes itself and widget
changes inside it do not re-run the whole script.

## Scoring (`core/engine.py`)

- **Sub-scores** (0-100, higher is better): Air from US AQI, Heat from WBGT, Sun from UV, Sky from rain and gusts.
- **Pulse Score** = 0.45 x weighted mean(Air 38%, Heat 27%, Sun 17%, Sky 18%) + 0.55 x the worst sub-score.
- **WBGT** is estimated from temperature, humidity (Stull wet-bulb) and shortwave radiation (globe approximation).
- **Activity fit** = 100 x product of (1 - penalty) over air, heat, UV, rain, wind and darkness. Penalties are scaled by
  the activity (intensity, outdoor or indoor) and the health profile.
- **Microclimate**: shade and greenery cool and cut UV, roads raise PM exposure, AC halls filter air to about 35%,
  naturally ventilated halls to about 60%.
- **Footfall**: campus population x presence curve (about 7% overnight, 100% mid-day weekday), spread across zones by
  each zone's activity curve and capacity.
- **Inhaled dose** = PM2.5 x breathing rate (8 to 55 L/min by exertion) x time; indoors counted at 50%.
- **Hydration** = 250 + 110 x intensity + 35 x max(0, WBGT - 20) x load factor, capped at 1.4 L per hour.

## UI notes

- Streamlit's HTML sanitiser strips inline `<svg>`, so graphics are self-contained SVGs embedded as data-URI `<img>`
  (`components.svg_img`). Their animations run inside the image.
- Light mode re-uses the same HTML: `theme.tone()` swaps status colours for darker equivalents in every HTML, SVG and
  Plotly payload, and `LIGHT_CSS` redefines the CSS variables.
- Widget styling targets Streamlit's `data-testid` and `role` attributes, not class names.
