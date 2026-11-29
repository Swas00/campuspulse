"""Dashboard page: sidebar controls, the live fragment, seven tabs, report builder and About page."""
from __future__ import annotations

from dataclasses import replace
from html import escape

import pandas as pd
import plotly.io as pio
import streamlit as st

import campuspulse.core.timetable as tt
import campuspulse.data.live as dl
import campuspulse.ui.charts as charts
import campuspulse.ui.components as ui
from campuspulse.core.engine import (
    SCENARIOS, WHO, all_activity_scores, apply_scenario, aqi_band, best_windows, briefing, build_alerts,
    compute_scores, explain, gear_list, hydration_plan, inhaled_pm25, presence, pulse_band, verdict, zone_states,
)
from campuspulse.data.reference import (
    ACTIVITIES, CAMPUSES, DEFAULT_ACTIVITY, DEFAULT_CAMPUS, DEFAULT_PROFILE, LEISURE, PROFILES,
)
from campuspulse.ui.theme import CSS, LIGHT_CSS, is_light, tone

AUTO_REFRESH_S = 300


def plot(fig, key: str | None = None) -> None:
    if is_light():
        fig = pio.from_json(tone(fig.to_json()))
    st.plotly_chart(fig, theme=None, config=charts.CONFIG, width="stretch", key=key)


def pick_spot(states: list[dict]) -> dict:
    """Best place for a break: comfortable, then least crowded; only places people actually hang out."""
    pool = [s for s in states if s["zone"].key in LEISURE]
    calm = [s for s in pool if s["comfort"] >= 65]
    return min(calm, key=lambda s: s["crowd"]) if calm else max(pool, key=lambda s: s["comfort"])


def day_part(ts: pd.Timestamp) -> str:
    h = ts.hour
    return "Morning" if 5 <= h < 12 else "Afternoon" if 12 <= h < 17 else "Evening" if 17 <= h < 21 else "Night"


# ----------------------------------------------------------------------------
# Sidebar - controls
# ----------------------------------------------------------------------------
def render_sidebar() -> tuple[str, str, str, bool, int, bool]:
    """Draw the sidebar and return (campus, profile, scenario, time-travel on, offset hours, auto-refresh)."""
    with st.sidebar:
        st.html(ui._c(f'''<div class="sbrand">{ui.svg_img(ui.PULSE_GLYPH, "width:30px;height:30px")}
            <div><div class="n">Campus<b>Pulse</b></div><div class="label">CHRIST University</div></div></div>'''))
        st.segmented_control("Theme", ["Dark", "Light"], default="Dark", required=True, key="theme_mode")
        campus = st.selectbox("Campus", list(CAMPUSES), index=list(CAMPUSES).index(DEFAULT_CAMPUS))
        profile_key = st.pills("Health profile", list(PROFILES), default=DEFAULT_PROFILE, required=True,
                               format_func=lambda k: PROFILES[k].name, key="profile_pick")
        st.caption(PROFILES[profile_key].blurb)
        scenario = st.selectbox("What-if scenario", list(SCENARIOS), format_func=lambda k: SCENARIOS[k],
                                help="Stress-test the advisor: re-shapes the live data into a different weather situation.")
        travel = st.toggle("Time travel", help="Look at the campus as it was or will be at another hour.")
        offset = 0
        if travel:
            offset = st.slider("Hours from now", -12, 60, 6, step=1, format="%+d h")
        auto = st.toggle("Auto-refresh every 5 min", value=True)
        if st.button("Refresh data now", width="stretch"):
            dl.clear_cache()
        st.html('<div class="srcbox" style="margin-top:.8rem"><b style="color:var(--text)">Sources</b><br>Open-Meteo weather &amp; '
                'CAMS air-quality model. Zone footfall is a <i>modelled</i> typical-weekday curve, not a sensor feed.</div>')
    return campus, profile_key, scenario, travel, offset, auto


# ----------------------------------------------------------------------------
# Dashboard (a fragment, so it can refresh itself on a timer and so widget
# changes inside it do not re-run the whole script)
# ----------------------------------------------------------------------------
def render_dashboard(campus: str, profile_key: str, scenario: str, travel: bool, offset: int) -> None:
    info = CAMPUSES[campus]
    prof = PROFILES[profile_key]
    data = dl.get_campus_data(campus, info["lat"], info["lon"])
    real_now = pd.Timestamp(dl.now_ist()).floor("h")
    view_ts = real_now + pd.Timedelta(hours=offset if travel else 0)
    idx = data.df.index
    view_ts = idx[idx.get_indexer([view_ts], method="nearest")[0]]
    travelling = travel and offset != 0
    df = data.df
    src = data.source
    if scenario != "live":
        df, src = apply_scenario(df, scenario), "scenario"
    data = replace(data, df=df, source=src, current=data.current if (scenario == "live" and not travelling) else {},
                   extras={"view_ts": view_ts})
    now_ts = data.now_ts

    # ---- scores -------------------------------------------------------
    now_raw = data.now_row()
    now_s = compute_scores(pd.DataFrame([now_raw], index=[now_ts]), prof).iloc[0]
    scored = compute_scores(df, prof)
    scored.loc[now_ts, now_s.index] = now_s.values            # keep tables consistent with the hero
    acts = all_activity_scores(scored, prof)
    brief = briefing(df, now_raw, now_ts, prof)
    alerts = build_alerts(scored, now_s, now_ts)
    nxt3 = scored[(scored.index >= now_ts) & (scored.index <= now_ts + pd.Timedelta(hours=3))]
    rain3 = float(nxt3.rain_prob.max())

    pop = info["population"]
    zstates = zone_states(now_raw, prof, now_ts, pop)
    spot = pick_spot(zstates)
    tips = []
    if brief["best"]:
        b = brief["best"]
        tips.append(f"Best outdoor window: {b['start']:%a %H:%M}–{b['end']:%H:%M} (Pulse {b['score']:.0f})")
    hp = hydration_plan(now_s.wbgt, 3, 1)
    tips.append(f"Hard outdoor training right now needs about {hp['rate_ml_h']:.0f} ml of fluid per hour")
    tips.append(f"Calmest comfortable spot: {spot['zone'].name} ({spot['crowd']:.0f}% busy)")
    tips.append(f"PM2.5 is {now_s.pm25 / WHO['pm25']:.1f}× the WHO 24-hour guideline")

    seen = st.session_state.setdefault("seen_alerts", set())
    for a in alerts:
        if a.level == "critical" and a.title not in seen:
            st.toast(f"{a.title}: {a.detail}", icon=":material/warning:")
            seen.add(a.title)

    # ---- header + hero --------------------------------------------------
    st.html(ui.topbar(campus, src, now_ts if travelling else pd.Timestamp(dl.now_ist()), travelling,
                      SCENARIOS[scenario] if scenario != "live" else None))
    st.html(ui.CLOCK_JS, unsafe_allow_javascript=True)
    st.html(ui.hero(brief, now_s, now_ts, rain3, prof.name, f"{now_ts:%A} {day_part(now_ts).lower()}"))
    st.html(ui.ticker(alerts, tips))
    if data.source in ("cached", "simulated"):
        st.warning(data.note, icon=":material/cloud_off:")

    t_live, t_adv, t_zone, t_fc, t_net, t_plan, t_about = st.tabs(
        ["Live Pulse", "Activity Advisor", "Campus Zones", "Forecast Lab", "Campus Network", "Planner & Report", "About"])

    # ===================================================================== LIVE
    with t_live:
        st.html(ui.section("Next 18 hours", "Hour by <em>hour</em>", "Each card is the Pulse Score for that hour. The coloured edge is the status band."))
        st.html(ui.hours_strip(scored, now_ts))
        c1, c2 = st.columns([1.7, 1], gap="large")
        with c1:
            st.html(ui.section("Conditions", "The <em>shape</em> of the next three days",
                               "Air quality, temperature and heat stress, and sun and rain on one shared clock. The dotted line is now."))
            plot(charts.timeline(scored, now_ts), "tl")
        with c2:
            st.html(ui.section("Advisories", "What needs <em>attention</em>"))
            st.html(ui.alert_cards(alerts))
            st.html(ui.section("Pollutants", "Against the <em>WHO</em> limits"))
            plot(charts.pollutant_bars(now_s), "poll")

    # ===================================================================== ADVISOR
    with t_adv:
        st.html(ui.section("Activity advisor", "Should you go <em>outside</em>?",
                           "Pick an activity. The engine scores it against air, heat, UV, rain, wind and light, tuned to your health profile."))
        act_key = st.pills("Activity", list(ACTIVITIES), default=DEFAULT_ACTIVITY, required=True,
                           format_func=lambda k: ACTIVITIES[k].name, key="act_pick")
        dur = st.slider("Session length (hours)", 1, 3, 1, key="act_dur")
        act = ACTIVITIES[act_key]
        score_now = float(acts.loc[now_ts, act_key])
        reasons = explain(scored, act, prof, now_ts)
        a1, a2 = st.columns([1, 1.15], gap="large")
        with a1:
            st.html(ui.verdict_card(act, score_now, reasons, "right now" if not travelling else f"{now_ts:%a %H:%M}"))
            best_now = acts.loc[now_ts].sort_values(ascending=False)
            if score_now < 62:
                alt = best_now.index[0] if best_now.index[0] != act_key else best_now.index[1]
                st.html(f'<div class="prose" style="margin-top:.2rem">Better right now: <b>{escape(ACTIVITIES[alt].name)}</b> '
                        f'({best_now[alt]:.0f}/100).</div>')
            st.html(ui.section("Timing", "Best <em>windows</em> ahead", f"Top {dur}-hour stretches in the next 3 days, 05:00–22:00."))
            st.html(ui.window_cards(best_windows(acts[act_key], dur, now_ts, 3)))
            hyd = hydration_plan(now_s.wbgt, act.intensity, dur)
            best_w = best_windows(acts[act_key], dur, now_ts, 1)
            pm_best = float(scored.loc[best_w[0]["start"]:best_w[0]["end"] - pd.Timedelta(hours=1), "pm25"].mean()) if best_w else now_s.pm25
            d_now = inhaled_pm25(now_s.pm25, act.intensity, dur, act.outdoor)
            d_best = inhaled_pm25(pm_best, act.intensity, dur, act.outdoor)
            d_in = inhaled_pm25(now_s.pm25, act.intensity, dur, False)
            st.html(ui.section("Exposure", "What you would <em>breathe in</em>", f"Estimated PM2.5 dose for {dur} h of {escape(act.name.lower())}: concentration × breathing rate × time."))
            st.html(ui.dose_card(d_now, d_best, d_in))
            st.html(ui.section("Prepare", "Hydration &amp; <em>gear</em>"))
            st.html(ui._c(f'<div class="card"><div class="label">Fluid plan · {dur} h</div>'
                          f'<div style="font-family:var(--serif);font-size:2rem;margin:.2rem 0">{hyd["total_ml"]:,.0f} <small class="mono" style="font-size:.75rem;color:var(--muted)">ml total</small></div>'
                          f'<div class="prose">About {hyd["rate_ml_h"]:.0f} ml per hour. Sip roughly {hyd["sip_ml"]:.0f} ml every 20 minutes.</div>'
                          f'<div style="height:.7rem"></div>{ui.gear_block(gear_list(now_s, act))}</div>'))
        with a2:
            st.html(ui.section("Right now", "Every activity, <em>ranked</em>"))
            rows = [{"name": a.name, "score": float(acts.loc[now_ts, k]), "why": explain(scored, a, prof, now_ts, 1)}
                    for k, a in ACTIVITIES.items()]
            rows.sort(key=lambda r: -r["score"])
            st.html(ui.activity_rows(rows))
        st.html(ui.section("Next 48 hours", "Suitability <em>heatmap</em>", "Green is go. Read across a row to find the right hour for one activity, down a column to see what works at one time."))
        plot(charts.activity_heatmap(acts, now_ts), "heat")

    # ===================================================================== ZONES
    with t_zone:
        st.html(ui.section("Campus zones", "Where on campus is it <em>best</em> to be?",
                           "A microclimate model adjusts the live reading for each spot: shade, greenery, road proximity and indoor air filtration. Footfall is a modelled weekday curve."))
        scrub = st.slider("Scrub time (hours ahead)", 0, 24, 0, key="zone_scrub", format="+%d h")
        zts = now_ts + pd.Timedelta(hours=scrub)
        zts = df.index[df.index.get_indexer([zts], method="nearest")[0]]
        zrow = now_raw if scrub == 0 else df.loc[zts]
        zst = zone_states(zrow, prof, zts, pop)
        zst_sorted = sorted(zst, key=lambda s: -(s["comfort"] - 0.25 * s["crowd"]))
        on_site = sum(s["people"] for s in zst)
        pick = pick_spot(zst)
        st.html(ui._c(f'<div class="card" style="margin-bottom:.4rem"><div class="label">Pick for {zts:%a %H:%M}</div>'
                      f'<div style="font-family:var(--serif);font-size:1.5rem;margin:.2rem 0">{escape(pick["zone"].name)}</div>'
                      f'<div class="prose">Comfort {pick["comfort"]:.0f}, AQI {pick["aqi"]:.0f}, {pick["temp"]:.1f} °C, '
                      f'about {pick["people"]:,} people there ({pick["crowd"]:.0f}% of capacity). {ui.KIND_LABEL[pick["zone"].kind]} spot.</div></div>'
                      f'<div class="prose" style="margin:.2rem 0 .6rem">On campus at {zts:%H:%M}: <b>≈ {on_site:,}</b> of roughly {pop:,} students and staff '
                      f'({presence(zts) * 100:.0f}%). Distribution is modelled from a typical weekday.</div>'))
        z1, z2 = st.columns([1.35, 1], gap="large")
        with z1:
            plot(charts.campus_map(zst, (info["lat"], info["lon"])), "zmap")
            st.caption("Marker colour = comfort band. Marker size = modelled footfall. Zone layout is indicative, not surveyed.")
        with z2:
            st.html(ui.zone_cards(zst_sorted))

    # ===================================================================== FORECAST
    with t_fc:
        st.html(ui.section("Forecast lab", "The next three <em>days</em>"))
        days = []
        for i, tag in enumerate(["Today", "Tomorrow", "Day after"]):
            date = (now_ts + pd.Timedelta(days=i)).normalize()
            g = scored[scored.index.normalize() == date]
            gd = g[(g.index.hour >= 6) & (g.index.hour <= 21)]
            if gd.empty:
                continue
            days.append(dict(tag=tag, date=date, pulse=gd.pulse.mean(), aqi_lo=g.aqi.min(), aqi_hi=g.aqi.max(),
                             t_lo=g.temp.min(), t_hi=g.temp.max(), uv=g.uv.max(), rain=g.rain_prob.max(), best=gd.pulse.idxmax()))
        st.html(ui.wrap_cols(ui.day_cards(days), max(len(days), 1)))
        st.html(ui.section("Pulse", "Hourly Pulse <em>Score</em>"))
        plot(charts.pulse_strip(scored, now_ts), "pstrip")
        st.html(ui.section("Daily rhythm", "How each day <em>compares</em>", "Same hour, different days. Spot the morning rush and the afternoon heat."))
        metric = st.pills("Metric", ["aqi", "temp", "pulse"], default="aqi", required=True,
                          format_func={"aqi": "Air quality", "temp": "Temperature", "pulse": "Pulse Score"}.get, key="metric")
        plot(charts.diurnal_overlay(scored, now_ts, metric), "diur")
        with st.expander("Raw hourly data (what the dashboard is built on)"):
            cols = ["temp", "feels", "rh", "wbgt", "uv", "rain_prob", "wind", "aqi", "pm25", "pm10", "pulse"]
            show = scored[(scored.index >= now_ts) & (scored.index < now_ts + pd.Timedelta(hours=48))][cols].round(1)
            st.html(ui.html_table(show))

    # ===================================================================== NETWORK
    with t_net:
        st.html(ui.section("Campus network", "All five campuses, <em>side by side</em>",
                           "Live conditions at each CHRIST campus, ranked by Pulse Score for your health profile."))
        allc = dl.get_many(CAMPUSES)
        rows = []
        for name, d in allc.items():
            r = d.now_row()
            s = compute_scores(pd.DataFrame([r], index=[d.now_ts]), prof).iloc[0]
            rows.append(dict(name=name, city=CAMPUSES[name]["city"], short=CAMPUSES[name]["short"], pulse=float(s.pulse),
                             aqi=float(s.aqi), temp=float(s.temp), feels=float(s.feels), pm25=float(s.pm25), source=d.source))
        rows.sort(key=lambda r: -r["pulse"])
        n1, n2 = st.columns([1.5, 1], gap="large")
        with n1:
            st.html(ui.campus_rows(rows, campus))
        with n2:
            plot(charts.campus_compare(rows), "cmp")
        spread = max(r["aqi"] for r in rows) - min(r["aqi"] for r in rows)
        st.html(f'<div class="prose">Cleanest air right now: <b>{escape(min(rows, key=lambda r: r["aqi"])["name"])}</b>. '
                f'The gap between the best and worst campus is <b>{spread:.0f} AQI points</b>. This view always uses live data, '
                f'regardless of the what-if scenario.</div>')

    # ===================================================================== PLANNER
    with t_plan:
        st.html(ui.section("Planner", "Plan the <em>day</em> around the air"))
        p1, p2 = st.columns(2, gap="large")
        future = [t for t in df.index if t >= now_ts and 6 <= t.hour <= 21 and t <= now_ts + pd.Timedelta(hours=60)]
        with p1:
            st.html(ui.section("Break planner", "Got a free <em>period</em>?", "Tell us when your gap is and we will suggest what to do and where."))
            start = st.selectbox("Free period starts", future, format_func=lambda t: f"{t:%a %d %b · %H:%M}", key="brk_start")
            length = st.slider("Length (hours)", 1, 3, 1, key="brk_len")
            window = scored[(scored.index >= start) & (scored.index < start + pd.Timedelta(hours=length))]
            wavg = acts.loc[window.index].mean().sort_values(ascending=False)
            mid = window.index[len(window) // 2]
            zs = zone_states(df.loc[mid], prof, mid, pop)
            zbest = pick_spot(zs)
            top3 = "".join(f'<div class="win" style="--c:{verdict(v)[1]};--i:{i}"><div class="w1">{escape(ACTIVITIES[k].name)}</div>'
                           f'<div class="w2">{v:.0f}/100 · {verdict(v)[0]}</div></div>' for i, (k, v) in enumerate(wavg.head(3).items()))
            st.html(ui._c(f'<div class="label" style="margin:.4rem 0">Best uses of this break</div>{top3}'
                          f'<div class="card" style="margin-top:.8rem"><div class="label">Where to spend it</div>'
                          f'<div style="font-family:var(--serif);font-size:1.4rem;margin:.2rem 0">{escape(zbest["zone"].name)}</div>'
                          f'<div class="prose">Comfort {zbest["comfort"]:.0f}, AQI {zbest["aqi"]:.0f}, {zbest["temp"]:.1f} °C, about {zbest["people"]:,} people ({zbest["crowd"]:.0f}% of capacity).</div></div>'))
        with p2:
            st.html(ui.section("Event go / no-go", "Hosting something <em>outdoors</em>?", "Find the hours that clear the GO threshold for an event type."))
            ev_key = st.selectbox("Event type", ["event", "football", "cricket", "basketball", "run", "yoga"],
                                  format_func=lambda k: ACTIVITIES[k].name, key="ev_type")
            ev_len = st.slider("Event length (hours)", 1, 6, 2, key="ev_len")
            plot(charts.event_blocks(acts[ev_key], now_ts), "evt")
            wins = best_windows(acts[ev_key], ev_len, now_ts, 3, day_from=6, day_to=21)
            st.html(ui.window_cards(wins))
            if wins and wins[0]["score"] < 62:
                st.html('<div class="prose">No window clears the GO threshold. Plan an indoor fallback.</div>')

        st.html(ui.section("My timetable", "Plan around your <em>classes</em>",
                           "Upload your timetable (CSV with Day, Start, End, Course) or edit the sample. CampusPulse finds your free periods and suggests what to do and where."))
        if "tt_df" not in st.session_state:
            st.session_state["tt_df"] = tt.SAMPLE.copy()
        u1, u2 = st.columns([2, 1], gap="large")
        with u2:
            up = st.file_uploader("Import CSV", type=["csv"], key="tt_upload", label_visibility="collapsed")
            st.download_button("Download CSV template", tt.SAMPLE.to_csv(index=False).encode(), file_name="timetable_template.csv",
                               mime="text/csv", width="stretch")
            min_gap = st.select_slider("Smallest gap to show", [20, 30, 45, 60], value=30, format_func=lambda m: f"{m} min", key="tt_min")
            if up is not None and st.session_state.get("tt_loaded") != up.file_id:
                try:
                    st.session_state["tt_df"] = pd.read_csv(up)
                    st.session_state["tt_loaded"] = up.file_id
                    st.session_state["tt_rev"] = st.session_state.get("tt_rev", 0) + 1
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Could not read that file: {exc}")
        with u1:
            edited = st.data_editor(st.session_state["tt_df"], num_rows="dynamic", width="stretch", hide_index=True,
                                    key=f"tt_editor_{st.session_state.get('tt_rev', 0)}",
                                    column_config={"Day": st.column_config.SelectboxColumn("Day", options=tt.DAYS, required=True),
                                                   "Start": st.column_config.TextColumn("Start", help="HH:MM, 24-hour"),
                                                   "End": st.column_config.TextColumn("End", help="HH:MM, 24-hour")})
        clean, problems = tt.parse(edited)
        for p in problems[:5]:
            st.warning(p, icon=":material/error:")
        if len(clean):
            gaps = tt.free_gaps(clean, now_ts, 3, min_gap)[:6]
            for g in gaps:
                hrs = scored[(scored.index >= g["start"].floor("h")) & (scored.index < g["end"])]
                if hrs.empty:
                    hrs = scored.loc[[now_ts]]
                avg = acts.loc[hrs.index].mean()
                ok = [k for k in avg.index if ACTIVITIES[k].intensity < 3 or g["minutes"] >= 45]
                top = avg[ok].sort_values(ascending=False).head(2)
                mid = hrs.index[len(hrs) // 2]
                g["top"] = [(ACTIVITIES[k].name, float(v)) for k, v in top.items()]
                g["score"] = float(top.iloc[0])
                g["spot"] = pick_spot(zone_states(df.loc[mid], prof, mid, pop))["zone"].name
            st.html(ui.section("Your free periods", "Next <em>breaks</em>", f"{len(clean)} classes loaded."))
            st.html(ui.gap_cards(gaps))
        elif not problems:
            st.info("Add at least one class to see your free periods.")

        st.html(ui.section("Report", "Take it <em>with you</em>", "Download a briefing or the underlying hourly data."))
        md = build_report(campus, prof.name, now_ts, now_s, brief, alerts, acts, scored, zst_sorted, src)
        d1, d2, _ = st.columns([1, 1, 2])
        d1.download_button("Download briefing (.md)", md, file_name=f"campuspulse_{info['short'].lower()}_{now_ts:%Y%m%d_%H%M}.md",
                           mime="text/markdown", width="stretch")
        csv = scored.round(2).to_csv().encode()
        d2.download_button("Download hourly data (.csv)", csv, file_name=f"campuspulse_{info['short'].lower()}_hourly.csv",
                           mime="text/csv", width="stretch")

    # ===================================================================== ABOUT
    with t_about:
        st.html(about_html())

    st.html(ui.footer(data.note or "", pd.Timestamp(data.fetched_at)))


def zone_rows_for_report(zst) -> str:
    return "\n".join(f"| {s['zone'].name} | {s['comfort']:.0f} | {s['aqi']:.0f} | {s['temp']:.1f} | {s['crowd']:.0f}% |" for s in zst)


def build_report(campus, profile, now_ts, now_s, brief, alerts, acts, scored, zst, src) -> str:
    label, _, _ = pulse_band(brief["pulse"])
    best = acts.loc[now_ts].sort_values(ascending=False).head(5)
    lines = [f"# CampusPulse briefing - {campus}", "",
             f"*{now_ts:%A %d %B %Y, %H:%M} IST · profile: {profile} · data: {src}*", "",
             f"## Pulse Score: {brief['pulse']:.0f} ({label})", "", brief["text"], "",
             "## Conditions", "",
             f"- US AQI {now_s.aqi:.0f} ({aqi_band(now_s.aqi)[0]}), PM2.5 {now_s.pm25:.0f} ug/m3 ({now_s.pm25 / WHO['pm25']:.1f}x WHO)",
             f"- Temperature {now_s.temp:.1f} C, feels like {now_s.feels:.1f} C, humidity {now_s.rh:.0f}%, WBGT {now_s.wbgt:.1f} C",
             f"- UV index {now_s.uv:.1f}, wind {now_s.wind:.0f} km/h (gusts {now_s.gust:.0f}), rain chance {now_s.rain_prob:.0f}%", "",
             "## Advisories", ""] + [f"- **{a.title}** - {a.detail}" for a in alerts] + ["", "## Best activities now", ""]
    lines += [f"- {ACTIVITIES[k].name}: {v:.0f}/100 ({verdict(v)[0]})" for k, v in best.items()]
    lines += ["", "## Campus zones (modelled)", "", "| Zone | Comfort | AQI | Temp C | Footfall |", "|---|---|---|---|---|",
              zone_rows_for_report(zst), "", "---",
              "Sources: Open-Meteo forecast API and CAMS air-quality model. Zone microclimate and footfall are modelled estimates."]
    return "\n".join(lines)


def about_html() -> str:
    req = [
        ("Real-time", "Pulls live weather and air-quality feeds from Open-Meteo, refreshes itself every 5 minutes, ticks a live IST clock, and can time-travel across the forecast."),
        ("Smart", "A rule-based engine turns raw numbers into a Pulse Score, per-activity suitability, best-window search, alerts, hydration and gear advice, personalised by health profile."),
        ("CHRIST environment", "Covers all five CHRIST campuses and models nine on-campus zones: academic blocks, library, food court, sports ground, courts, amphitheatre, hostel lawns, main gate and convention centre."),
        ("Python + Streamlit", "Streamlit (UI, fragments, tabs), pandas and numpy (engine), Plotly (charts and map), requests (APIs). No other framework."),
    ]
    reqs = "".join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in req)
    meth = [
        ("Pulse Score", "0.45 × weighted mean(Air 38%, Heat 27%, Sun 17%, Sky 18%) + 0.55 × the worst sub-score. One bad factor drags the whole score down."),
        ("Air", "US AQI mapped through a piecewise penalty curve, scaled by the profile (asthma ×1.45) and by breathing rate for the activity."),
        ("Heat", "Wet-bulb globe temperature estimated from temperature, humidity (Stull wet-bulb) and shortwave radiation (globe approximation)."),
        ("Activity fit", "100 × Π(1 − penalty): air, heat, UV, rain, wind and darkness combine multiplicatively, so each hazard compounds the others."),
        ("Microclimate", "Shade and greenery cool and reduce UV, roads raise PM exposure, AC halls filter air to about 35%, naturally ventilated halls to about 60%."),
        ("Inhaled dose", "PM2.5 concentration × breathing rate (8 to 55 L/min by exertion) × time; indoors counted at 50%."),
        ("Hydration", "Fluid rate = 250 + 110 × intensity + 35 × max(0, WBGT − 20) × load factor, capped at 1.4 L per hour."),
    ]
    terms_rows = [
        ("Pulse Score", "Overall outdoor comfort from 0 to 100, combining air, heat, sun and sky. Higher is better."),
        ("US AQI", "Air Quality Index. 0-50 good, 51-100 moderate, 101-150 unhealthy for sensitive groups, 151-200 unhealthy, 201+ very unhealthy or worse."),
        ("PM2.5 / PM10", "Fine particles under 2.5 or 10 micrometres across. PM2.5 reaches deep into the lungs. WHO 24-hour guideline: 15 and 45 µg/m³."),
        ("NO2, SO2, O3, CO", "Gases from traffic, industry and sunlight chemistry. Shown against WHO guideline values in the pollutant chart."),
        ("WBGT", "Wet-bulb globe temperature: heat stress from temperature, humidity and sun together. Above about 28 °C, hard exercise gets risky."),
        ("Feels like", "Apparent temperature, what the weather feels like once humidity and wind are included."),
        ("UV index", "Strength of sunburn-causing radiation. 3 and above needs sun protection; 8 and above is very high."),
        ("Suitability", "A 0-100 score for one activity in one hour. It multiplies together penalties for air, heat, UV, rain, wind and darkness."),
        ("Health profile", "Tightens or relaxes the limits: asthma is stricter on air, heat-sensitive stricter on heat and sun."),
        ("What-if scenario", "Reshapes the live forecast into a smog episode, heatwave, storm or perfect morning to test the advice."),
        ("Time travel", "Views the campus as it was or will be at another hour within the forecast window."),
        ("CAMS", "Copernicus Atmosphere Monitoring Service, the atmospheric model behind the air-quality numbers."),
    ]
    terms = "".join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in terms_rows)
    meths = "".join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in meth)
    return ui._c(f'''
    {ui.section("About", "How CampusPulse <em>works</em>", "A smart dashboard that tells CHRIST students and staff when, where and how to be outdoors.")}
    <div class="card"><div class="label">Brief → implementation</div><table class="tbl" style="margin-top:.6rem">{reqs}</table></div>
    <div style="height:1rem"></div>
    <div class="card"><div class="label">Key terms</div><table class="tbl" style="margin-top:.6rem">{terms}</table></div>
    <div style="height:1rem"></div>
    <div class="card"><div class="label">Methodology</div><table class="tbl" style="margin-top:.6rem">{meths}</table></div>
    <div style="height:1rem"></div>
    <div class="card"><div class="label">Honest limits</div><div class="prose" style="margin-top:.5rem">
      Air quality comes from the CAMS atmospheric model (about 11 km grid), not a sensor on the campus, so street-level readings can differ.
      Campus coordinates are approximate and the zone layout is indicative. Zone footfall spreads an approximate 14,000-person campus population using a typical weekday curve and is not a live count.
      Scores are guidance, not medical advice. If the network is down the app falls back to the last good data on disk, then to a clearly labelled simulation.
    </div></div>''')


# ----------------------------------------------------------------------------
def main() -> None:
    """Entry point called by app.py on every Streamlit rerun."""
    st.set_page_config(page_title="CampusPulse · CHRIST University", page_icon=":material/ecg_heart:",
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(CSS, unsafe_allow_html=True)
    if st.session_state.get("theme_mode") == "Light":
        st.markdown(LIGHT_CSS, unsafe_allow_html=True)
    campus, profile_key, scenario, travel, offset, auto = render_sidebar()
    frag = st.fragment(render_dashboard, run_every=AUTO_REFRESH_S if auto else None)
    frag(campus, profile_key, scenario, travel, offset)
