# CampusPulse

**A real-time environmental health and activity advisor for CHRIST (Deemed to be University).**
Smart Dashboard Application · built with Python and Streamlit.

CampusPulse reads live weather and air-quality data for each CHRIST campus and turns it into
decisions: *should I run now, where on campus is the air best, when is the next good window,
is the heat safe for football practice, should the open-air event go ahead?*

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

No API key needed. Data comes from [Open-Meteo](https://open-meteo.com) (weather, UV, radiation) and its
air-quality endpoint (CAMS model: US AQI, PM2.5, PM10, NO2, SO2, O3, CO, dust).
Tested on Streamlit 1.67, Plotly 7.2, pandas 3.1, Python 3.15 (any recent Python 3.11+ should work).

## How it meets the brief

| Brief | Where it lives |
|---|---|
| **Real-time** | Live API feeds, 5-minute auto-refresh (`st.fragment(run_every=…)`), ticking IST clock, time-travel across the forecast, resilience chain live → disk cache → labelled simulation |
| **Smart** | Rule-based engine in `engine.py`: Pulse Score, per-activity suitability, best-window search, alerts, hydration and gear advice, personalised by health profile, what-if scenarios |
| **CHRIST environment** | Five campuses (Hosur Road, Bannerghatta Road, Kengeri, Yeshwanthpur, Delhi NCR) and nine on-campus zones with a microclimate and footfall model |
| **Python + Streamlit** | Streamlit, pandas, numpy, Plotly, requests |

## Tabs

1. **Live Pulse** - hour-by-hour cards, 3-day timeline (AQI, temperature, WBGT heat stress, UV, rain), pollutants against WHO limits, active advisories.
2. **Activity Advisor** - pick an activity and duration: verdict, reasons, best windows ahead, inhaled PM2.5 dose (now vs best window vs indoors), hydration plan, gear checklist, all activities ranked, 48-hour suitability heatmap.
3. **Campus Zones** - map and cards for library, sports ground, food court, courts, lawns, gate and more, with a time scrubber.
4. **Forecast Lab** - three-day outlook cards, hourly Pulse, day-over-day comparison, raw data table.
5. **Campus Network** - all five campuses ranked live (Delhi NCR vs Bengaluru makes the contrast obvious).
6. **Planner & Report** - break planner for free periods, **timetable import** (CSV or in-app editor: finds your free periods and suggests an activity and a place for each), event go / no-go finder, downloadable briefing (.md) and hourly data (.csv).
7. **About** - methodology and honest limits.

Critical alerts also pop up as toast notifications.

Sidebar: **Dark / Light theme**, campus, health profile (everyone / asthma / heat-sensitive / athlete), **what-if scenario**
(smog episode, heatwave, monsoon thunderstorm, crisp morning), **time travel**, auto-refresh.

## Demo script

1. Open the app: show the live Pulse Score, the ticking clock, `LIVE DATA` chip.
2. Switch the profile to *Asthma / allergy* and watch the scores tighten.
3. Pick **Winter smog episode**: the hero turns amber, the ECG goes irregular, advisories fire, outdoor sports drop to *Avoid*, indoor options rise.
4. Enable **Time travel**, jump to tomorrow morning, open **Activity Advisor** for the best running window.
5. **Campus Zones**: scrub the time slider and watch footfall and comfort shift.
6. **Campus Network**: compare Delhi NCR with Bengaluru.
7. **Planner & Report**: download the briefing.

## Files

```
app.py          Streamlit UI, tabs, wiring
engine.py       scoring, activity suitability, microclimate, alerts, scenarios
data_layer.py   Open-Meteo client, TTL cache, disk fallback, offline simulation
campus_data.py  campuses, zones, activities, health profiles
charts.py       Plotly figures
ui.py           HTML component builders
theme.py        palette + stylesheet
```

## Honest limits

- Air quality is a ~11 km model grid, not a sensor on campus, so the four Bengaluru campuses often share the same AQI.
- Campus coordinates are approximate and the zone layout is indicative; edit `campus_data.py` with surveyed values.
- Footfall: Central Campus uses the supplied ~14,000 people on a busy weekday, spread across zones by a typical-weekday curve (about 7% overnight residents, 100% mid-day). Populations for the other campuses are placeholders in `campus_data.py`. It is modelled, not a live count; plug in Wi-Fi or turnstile data to make it real.
- Scores are guidance, not medical advice.
