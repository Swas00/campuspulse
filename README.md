# CampusPulse

**A real-time environmental health and activity advisor for CHRIST (Deemed to be University).**
Smart Dashboard Application, built with Python and Streamlit.

CampusPulse reads live weather and air-quality data for each CHRIST campus and turns it into decisions:
*should I run now, where on campus is the air best, when is the next good window, is the heat safe for
football practice, should the open-air event go ahead?*

## Contents

1. [Quick start](#quick-start)
2. [Features](#features)
3. [How it meets the brief](#how-it-meets-the-brief)
4. [Using the dashboard](#using-the-dashboard)
5. [Demo script](#demo-script)
6. [Project structure](#project-structure)
7. [Configuration](#configuration)
8. [Testing](#testing)
9. [Deployment](#deployment)
10. [Data sources and limits](#data-sources-and-limits)
11. [Troubleshooting](#troubleshooting)

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

No API key is needed. Tested on Streamlit 1.67, Plotly 7.2 and pandas 3.1 (Python 3.11 or newer).
If the network is down, the app shows the last good data from disk, then a clearly labelled simulation.

## Features

| Area | What you get |
|---|---|
| **Real-time** | Live feeds, 5-minute auto-refresh, ticking IST clock, time travel across the forecast |
| **Pulse Score** | One 0-100 number from air, heat, sun and sky, personalised by health profile |
| **Activity advisor** | 11 activities scored per hour, best windows, hydration plan, gear list, inhaled PM2.5 dose |
| **Campus zones** | Nine on-campus zones with a microclimate model and footfall (about 14,000 people at peak) |
| **Network view** | All five CHRIST campuses ranked live |
| **Planner** | Break planner, event go / no-go finder, timetable import, downloadable briefing and CSV |
| **Alerts** | Ticker, advisory cards and toast pop-ups for critical conditions |
| **What-if** | Smog episode, heatwave, monsoon thunderstorm, crisp morning |
| **Themes** | Dark and Light |

## How it meets the brief

| Brief | Where it lives |
|---|---|
| Real-time | `campuspulse/data/live.py`, `st.fragment(run_every=...)` in `dashboard.py` |
| Smart | `campuspulse/core/engine.py` (scoring, advice, alerts, scenarios) |
| CHRIST environment | `campuspulse/data/reference.py` (five campuses, nine zones, populations) |
| Python and Streamlit | Streamlit, pandas, numpy, Plotly, requests |

## Using the dashboard

Sidebar: **theme**, **campus**, **health profile** (everyone, asthma / allergy, heat-sensitive, training athlete),
**what-if scenario**, **time travel**, **auto-refresh**, **refresh now**.

| Tab | Purpose |
|---|---|
| Live Pulse | Hour-by-hour cards, three-day timeline, pollutants against WHO limits, advisories |
| Activity Advisor | Verdict for an activity and duration, best windows, dose, hydration, 48-hour heatmap |
| Campus Zones | Map and cards per zone with a time scrubber and a pick for the best break spot |
| Forecast Lab | Three-day outlook, hourly Pulse, day-over-day comparison, raw data |
| Campus Network | Five campuses side by side |
| Planner & Report | Break planner, event finder, timetable import, report download |
| About | Brief-to-implementation table, key terms, methodology, honest limits |

### Timetable import

Upload a CSV or edit the table in the page. Columns: `Day, Start, End, Course` (24-hour `HH:MM`;
`9:30` and `2:15 pm` also work). A template is in [`samples/timetable_template.csv`](samples/timetable_template.csv).
CampusPulse finds the gaps between classes over the next three days and suggests an activity and a place for each.

## Demo script

1. Open the app and show the live Pulse Score, the ticking clock and the `LIVE DATA` chip.
2. Switch the profile to *Asthma / allergy* and watch the scores tighten.
3. Pick **Winter smog episode**: the hero turns amber, the heartbeat goes irregular, alerts fire, outdoor sport drops to *Avoid*.
4. Turn on **Time travel**, jump to tomorrow morning, open **Activity Advisor** for the best running window.
5. **Campus Zones**: scrub the time slider and watch footfall and comfort shift.
6. **Campus Network**: compare Delhi NCR with Bengaluru.
7. **Planner & Report**: load the sample timetable, then download the briefing.
8. Flip the theme to **Light**.

## Project structure

```
app.py                         Streamlit entry point (calls campuspulse.dashboard.main)
campuspulse/
  dashboard.py                 Sidebar, live fragment, seven tabs, report builder, About page
  data/
    reference.py               Campuses, zones, activities, health profiles (edit here)
    live.py                    Open-Meteo client, TTL cache, disk fallback, offline simulation
  core/
    engine.py                  Pulse Score, activity fit, microclimate, footfall, alerts, scenarios
    timetable.py               Timetable parsing and free-period finder
  ui/
    theme.py                   Palette, dark and light stylesheets, colour swap for light mode
    components.py              HTML builders (hero, cards, ticker, tables)
    charts.py                  Plotly figures and the campus map
samples/timetable_template.csv Example timetable
tests/                         pytest suite (unit tests and end-to-end app smoke tests)
.streamlit/config.toml         Streamlit theme and server settings
docs/ARCHITECTURE.md           Data flow and scoring formulas
docs/DEPLOYMENT.md             Hosting options (and why not Vercel)
```

Dependencies flow one way: `data` and `core` know nothing about Streamlit or the UI;
`ui` depends on them; `dashboard` ties it together.

## Configuration

| To change | Edit |
|---|---|
| Campus coordinates or populations | `CAMPUSES` in `campuspulse/data/reference.py` |
| On-campus zones, capacities, footfall peaks | `ZONES` in the same file |
| Activity sensitivities | `ACTIVITIES` in the same file |
| Auto-refresh interval | `AUTO_REFRESH_S` in `campuspulse/dashboard.py` |
| API cache lifetimes | `LIVE_TTL`, `FAIL_TTL` in `campuspulse/data/live.py` |

Only Central Campus has the supplied figure of about 14,000 people. The other campuses use placeholder populations.

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

42 tests: engine and timetable unit tests, offline-fallback tests, and end-to-end runs of the real app across
both themes, every health profile, every activity, every scenario, every campus and the time-travel range.
They run offline, using the built-in simulator instead of the API.

## Deployment

Streamlit needs a host that runs a long-lived process. **Vercel does not work** (serverless, no WebSockets).
Use [Streamlit Community Cloud](https://share.streamlit.io): repo `Swas00/campuspulse`, branch `main`, main file `app.py`.
Hugging Face Spaces, Render and Railway also work. Step-by-step in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Data sources and limits

- Weather: [Open-Meteo](https://open-meteo.com) forecast API. Air quality: its air-quality endpoint (CAMS model).
- Air quality is a model grid of about 11 km, not a sensor on campus, so the Bengaluru campuses often share the same AQI.
- Campus coordinates are approximate and the zone layout is indicative.
- Footfall is modelled from a typical weekday curve, not a live count.
- Scores are guidance, not medical advice.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `SIMULATED` or `CACHED` chip | No network. Reconnect and press **Refresh data now**. |
| Map is blank | Map tiles load from the internet. Check your connection. |
| Fonts look plain | Google Fonts could not load; the app falls back to system fonts. |
| Port in use | `streamlit run app.py --server.port 8502` |
