"""CampusPulse scoring + advisory engine (pure pandas / numpy, no Streamlit).

Everything the dashboard says is derived here from explicit, documented rules:
  * Pulse Score  - overall 0-100 outdoor comfort (air, heat, sun, sky)
  * Activity suitability - per-activity 0-100 for every forecast hour
  * Microclimate - per-zone adjustments (shade, greenery, traffic, indoor filtration)
  * Alerts, hydration, gear and plain-language briefing
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from campuspulse.data.reference import ACTIVITIES, ZONES, Activity, Profile, Zone

# --------------------------------------------------------------------------
# Reference scales
# --------------------------------------------------------------------------
AQI_BANDS = [
    (50, "Good", "#3FD39B"),
    (100, "Moderate", "#F2C94C"),
    (150, "Unhealthy for sensitive groups", "#F29A4A"),
    (200, "Unhealthy", "#EF5D5D"),
    (300, "Very unhealthy", "#C45BD8"),
    (500, "Hazardous", "#9B2C4F"),
]
AQ_X = [0, 50, 100, 150, 200, 300, 500]
AQ_Y = [0, 5, 28, 55, 80, 94, 100]

# WHO 2021 air-quality guideline values (ug/m3). 24-h unless noted.
WHO = {"pm25": 15.0, "pm10": 45.0, "no2": 25.0, "so2": 40.0, "o3": 100.0, "co": 4000.0}
POLLUTANT_LABEL = {"pm25": "PM2.5", "pm10": "PM10", "no2": "NO2", "so2": "SO2", "o3": "Ozone", "co": "CO"}

PULSE_BANDS = [  # (min score, label, colour, headline)
    (80, "Prime", "#3FD39B", "A clear day to be outside."),
    (65, "Good", "#A3DE5F", "Mostly easy out there."),
    (50, "Fair", "#F2C94C", "Outdoors, with a little care."),
    (35, "Poor", "#F29A4A", "Keep it short, favour indoors."),
    (0, "Severe", "#EF5D5D", "Today is an indoor day."),
]
VERDICTS = [  # (min score, label, colour)
    (80, "Great window", "#3FD39B"),
    (62, "Good to go", "#A3DE5F"),
    (45, "Take care", "#F2C94C"),
    (28, "Not advised", "#F29A4A"),
    (0, "Avoid", "#EF5D5D"),
]
WMO = {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Rime fog",
       51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 61: "Light rain", 63: "Rain", 65: "Heavy rain",
       80: "Rain showers", 81: "Rain showers", 82: "Violent showers", 95: "Thunderstorm", 96: "Thunderstorm, hail",
       99: "Thunderstorm, hail"}


def aqi_band(aqi: float) -> tuple[str, str]:
    for hi, label, col in AQI_BANDS:
        if aqi <= hi:
            return label, col
    return AQI_BANDS[-1][1], AQI_BANDS[-1][2]


def pulse_band(score: float) -> tuple[str, str, str]:
    for lo, label, col, head in PULSE_BANDS:
        if score >= lo:
            return label, col, head
    return PULSE_BANDS[-1][1:]


def verdict(score: float) -> tuple[str, str]:
    for lo, label, col in VERDICTS:
        if score >= lo:
            return label, col
    return VERDICTS[-1][1:]


def weather_text(code: float) -> str:
    return WMO.get(int(code), "Variable")


def uv_band(uv: float) -> tuple[str, str]:
    if uv < 3:
        return "Low", "#3FD39B"
    if uv < 6:
        return "Moderate", "#F2C94C"
    if uv < 8:
        return "High", "#F29A4A"
    if uv < 11:
        return "Very high", "#EF5D5D"
    return "Extreme", "#C45BD8"


def wbgt_band(w: float) -> tuple[str, str]:
    if w < 25:
        return "Comfortable", "#3FD39B"
    if w < 28:
        return "Mild strain", "#F2C94C"
    if w < 30:
        return "High strain", "#F29A4A"
    return "Extreme strain", "#EF5D5D"


# --------------------------------------------------------------------------
# Physics helpers
# --------------------------------------------------------------------------
def wet_bulb(t, rh):
    """Stull (2011) wet-bulb approximation, valid for 5-99 %RH, -20-50 C."""
    rh = np.clip(rh, 5, 99)
    return (t * np.arctan(0.151977 * np.sqrt(rh + 8.313659)) + np.arctan(t + rh) - np.arctan(rh - 1.676331)
            + 0.00391838 * rh ** 1.5 * np.arctan(0.023101 * rh) - 4.686035)


def wbgt(t, rh, sw):
    """Outdoor WBGT estimate; globe temperature approximated from shortwave radiation."""
    tg = t + 0.0125 * np.clip(sw, 0, 1100)
    return 0.7 * wet_bulb(t, rh) + 0.2 * tg + 0.1 * t


# --------------------------------------------------------------------------
# Sub-scores and Pulse
# --------------------------------------------------------------------------
def _col(df: pd.DataFrame, name: str, default: float = 0.0) -> np.ndarray:
    return df[name].fillna(default).to_numpy(dtype=float)


def compute_scores(df: pd.DataFrame, profile: Profile) -> pd.DataFrame:
    """Return df + wbgt + air/heat/sun/sky sub-scores + pulse (all 0..100, higher = better)."""
    out = df.copy()
    out["wbgt"] = wbgt(_col(df, "temp"), _col(df, "rh", 60), _col(df, "sw"))
    air_pen = np.interp(_col(df, "aqi") * profile.aqi, AQ_X, AQ_Y)
    heat_pen = np.interp(out["wbgt"], [18, 22, 25, 28, 30, 32, 35], [0, 0, 8, 28, 55, 80, 97]) * profile.heat
    cold_pen = np.interp(_col(df, "feels"), [8, 12, 16], [30, 12, 0])
    uv_pen = np.interp(_col(df, "uv"), [0, 2, 4, 6, 8, 11], [0, 0, 8, 22, 42, 70]) * profile.uv
    rain_pen = (np.interp(_col(df, "rain_prob"), [0, 20, 50, 80, 100], [0, 2, 15, 40, 55])
                + np.interp(_col(df, "precip"), [0, 0.2, 1, 5], [0, 8, 25, 50])
                + np.where(_col(df, "wcode") >= 95, 35, 0))
    wind_pen = np.interp(_col(df, "gust"), [0, 25, 40, 55, 70], [0, 0, 10, 30, 55])
    out["air"] = 100 - np.clip(air_pen, 0, 100)
    out["heat"] = 100 - np.clip(np.maximum(heat_pen, cold_pen), 0, 100)
    out["sun"] = 100 - np.clip(uv_pen, 0, 100)
    out["sky"] = 100 * (1 - np.clip(rain_pen, 0, 100) / 100) * (1 - np.clip(wind_pen, 0, 100) / 100)
    subs = out[["air", "heat", "sun", "sky"]].to_numpy()
    weighted = subs @ np.array([0.38, 0.27, 0.17, 0.18])
    out["pulse"] = np.clip(0.45 * weighted + 0.55 * subs.min(axis=1), 0, 100)
    return out


# --------------------------------------------------------------------------
# Activity suitability
# --------------------------------------------------------------------------
HEAT_INTENSITY = {0.5: 0.5, 1.0: 0.6, 2.0: 0.85, 3.0: 1.1}
FACTORS = ("air", "heat", "uv", "rain", "wind", "dark")


def activity_penalties(df: pd.DataFrame, act: Activity, prof: Profile) -> pd.DataFrame:
    """Per-hour penalty points (0-100) for each hazard, for one activity."""
    if "wbgt" not in df.columns:
        df = compute_scores(df, prof)
    aqi = _col(df, "aqi")
    inhale = 1 + 0.18 * (act.intensity - 1)
    if act.outdoor:
        aqi_eff = aqi * inhale * prof.aqi
        heat_scale = act.heat * prof.heat * HEAT_INTENSITY.get(act.intensity, 0.8)
    else:
        aqi_eff = aqi * 0.5 * prof.aqi
        heat_scale = act.heat * prof.heat * 0.5
    air = np.interp(aqi_eff, AQ_X, AQ_Y)
    heat = np.interp(df["wbgt"], [18, 22, 25, 28, 30, 32, 35], [0, 0, 8, 28, 55, 80, 97]) * heat_scale
    if act.outdoor:
        heat = np.maximum(heat, np.interp(_col(df, "feels"), [8, 12, 16], [30, 12, 0]))
        uv = np.interp(_col(df, "uv"), [0, 2, 4, 6, 8, 11], [0, 0, 8, 22, 42, 70]) * act.uv * prof.uv
        rain = (np.interp(_col(df, "rain_prob"), [0, 20, 50, 80, 100], [0, 2, 15, 40, 55])
                + np.interp(_col(df, "precip"), [0, 0.2, 1, 5], [0, 8, 25, 50])
                + np.where(_col(df, "wcode") >= 95, 35, 0)) * act.rain
        wind = np.interp(_col(df, "gust"), [0, 25, 40, 55, 70], [0, 0, 10, 30, 55]) * act.wind
        dark = np.where(_col(df, "is_day") < 0.5, act.dark, 0.0)
    else:
        uv = np.zeros(len(df))
        rain = np.interp(_col(df, "rain_prob"), [0, 100], [0, 8]) * act.rain
        wind = np.zeros(len(df))
        dark = np.zeros(len(df))
    pen = pd.DataFrame({"air": air, "heat": heat, "uv": uv, "rain": rain, "wind": wind, "dark": dark},
                       index=df.index)
    return pen.clip(0, 100)


def activity_scores(df: pd.DataFrame, act: Activity, prof: Profile) -> pd.Series:
    pen = activity_penalties(df, act, prof)
    return pd.Series(100 * np.prod(1 - pen.to_numpy() / 100, axis=1), index=df.index)


def all_activity_scores(df: pd.DataFrame, prof: Profile) -> pd.DataFrame:
    base = df if "wbgt" in df.columns else compute_scores(df, prof)
    return pd.DataFrame({k: activity_scores(base, a, prof) for k, a in ACTIVITIES.items()}, index=df.index)


def explain(df: pd.DataFrame, act: Activity, prof: Profile, ts: pd.Timestamp, top: int = 2) -> list[str]:
    """Human reasons (largest penalties first) for one activity at one hour."""
    pen = activity_penalties(df.loc[[ts]], act, prof).iloc[0]
    row = df.loc[ts]
    texts = {
        "air": lambda: f"AQI {row.aqi:.0f} ({aqi_band(row.aqi)[0].lower()})",
        "heat": lambda: (f"heat stress WBGT {row.wbgt:.0f} C" if row.wbgt >= 24 else f"cool, feels {row.feels:.0f} C"),
        "uv": lambda: f"UV index {row.uv:.0f}",
        "rain": lambda: (f"{row.rain_prob:.0f}% rain chance" if row.wcode < 95 else "thunderstorm risk"),
        "wind": lambda: f"gusts {row.gust:.0f} km/h",
        "dark": lambda: "after dark, low light",
    }
    ranked = [(f, p) for f, p in pen.sort_values(ascending=False).items() if p >= 7]
    return [texts[f]() for f, _ in ranked[:top]]


def best_windows(scores: pd.Series, hours: int, start: pd.Timestamp, n: int = 3,
                 day_from: int = 5, day_to: int = 22) -> list[dict]:
    """Top non-overlapping windows of `hours` consecutive hours, from `start` onward."""
    s = scores[scores.index >= start]
    s = s[(s.index.hour >= day_from) & (s.index.hour < day_to)]
    if s.empty:
        return []
    roll = s.rolling(hours, min_periods=hours).mean().shift(-(hours - 1)).dropna()
    # keep only windows whose hours are actually contiguous
    ok = [t for t in roll.index if (t + pd.Timedelta(hours=hours - 1)) in s.index]
    roll = roll.loc[ok]
    picked: list[dict] = []
    for t, v in roll.sort_values(ascending=False).items():
        if all(abs((t - p["start"]).total_seconds()) >= hours * 3600 for p in picked):
            picked.append({"start": t, "end": t + pd.Timedelta(hours=hours), "score": float(v)})
        if len(picked) >= n:
            break
    return picked


# --------------------------------------------------------------------------
# Hydration, gear, alerts, briefing
# --------------------------------------------------------------------------
def hydration_plan(wbgt_c: float, intensity: float, hours: float) -> dict:
    rate = 250 + 110 * intensity + max(0.0, wbgt_c - 20) * 35 * (0.6 + 0.2 * intensity)
    rate = float(min(rate, 1400))
    return {"rate_ml_h": rate, "total_ml": rate * hours, "sip_ml": rate / 3.0}


VENT_L_MIN = {0.5: 8.0, 1.0: 15.0, 2.0: 30.0, 3.0: 55.0}   # breathing rate by exertion


def inhaled_pm25(pm25_ugm3: float, intensity: float, hours: float, outdoor: bool = True) -> float:
    """Approximate PM2.5 dose in ug: concentration x litres breathed. Indoors ~50% of outdoor."""
    m3 = VENT_L_MIN.get(intensity, 20.0) * 60 * hours / 1000.0
    return float(pm25_ugm3 * m3 * (1.0 if outdoor else 0.5))


def gear_list(row: pd.Series, act: Activity) -> list[tuple[str, str]]:
    g: list[tuple[str, str]] = []
    if act.outdoor and row.uv >= 3 and row.is_day:
        g.append(("Sun", "SPF 30+ sunscreen, cap or sunglasses"))
    if act.outdoor and row.aqi >= 151:
        g.append(("Air", "N95 / FFP2 mask if you must be outside"))
    elif act.outdoor and row.aqi >= 101:
        g.append(("Air", "Shorten the session, skip the hardest efforts"))
    if row.wbgt >= 26 and act.outdoor:
        g.append(("Heat", "Electrolytes, shade breaks every 20 min"))
    if row.rain_prob >= 40 and act.outdoor:
        g.append(("Rain", "Light rain shell, a dry bag for devices"))
    if row.feels < 16 and act.outdoor:
        g.append(("Cool", "A light layer for warm-up and cool-down"))
    if not row.is_day and act.outdoor:
        g.append(("Light", "Stay on lit paths, wear something reflective"))
    if not g:
        g.append(("Clear", "Nothing special needed, enjoy it"))
    return g


@dataclass
class Alert:
    level: str      # critical | warn | info
    title: str
    detail: str


def build_alerts(df: pd.DataFrame, now: pd.Series, now_ts: pd.Timestamp) -> list[Alert]:
    alerts: list[Alert] = []
    ahead = df[(df.index >= now_ts) & (df.index <= now_ts + pd.Timedelta(hours=6))]
    past3 = df[df.index <= now_ts - pd.Timedelta(hours=3)]
    label, _ = aqi_band(now.aqi)
    if now.aqi >= 201:
        alerts.append(Alert("critical", "Hazardous air on campus", f"AQI {now.aqi:.0f}. Stay indoors, mask up for any travel."))
    elif now.aqi >= 151:
        alerts.append(Alert("critical", "Unhealthy air quality", f"AQI {now.aqi:.0f} ({label}). Move training indoors."))
    elif now.aqi >= 101:
        alerts.append(Alert("warn", "Air quality dips for sensitive groups", f"AQI {now.aqi:.0f}. Asthma / allergy: limit outdoor time."))
    if len(past3):
        d = now.aqi - float(past3.aqi.iloc[-1])
        if d >= 30:
            alerts.append(Alert("warn", "Air quality worsening", f"AQI up {d:.0f} points over 3 h."))
    if len(ahead) and ahead.aqi.max() >= 101 > now.aqi:
        t = ahead.aqi.idxmax()
        alerts.append(Alert("info", "AQI expected to rise", f"Peaks near {ahead.aqi.max():.0f} around {t:%H:%M}."))
    if now.wbgt >= 30:
        alerts.append(Alert("critical", "Extreme heat strain", f"WBGT {now.wbgt:.0f} C. Suspend outdoor sport."))
    elif now.wbgt >= 28:
        alerts.append(Alert("warn", "High heat strain", f"WBGT {now.wbgt:.0f} C. Hydrate, rest in shade."))
    if now.uv >= 8:
        alerts.append(Alert("warn", f"UV index {now.uv:.0f}", "Very high. Cover up, avoid 11:00-15:00 in the open."))
    if len(ahead):
        if (ahead.wcode >= 95).any():
            t = ahead[ahead.wcode >= 95].index[0]
            alerts.append(Alert("critical", "Thunderstorm risk", f"Possible from {t:%H:%M}. Clear open grounds and courts."))
        elif ahead.rain_prob.max() >= 60:
            t = ahead.rain_prob.idxmax()
            alerts.append(Alert("warn", "Rain likely soon", f"{ahead.rain_prob.max():.0f}% chance near {t:%H:%M}."))
        if ahead.gust.max() >= 45:
            alerts.append(Alert("warn", "Strong gusts", f"Up to {ahead.gust.max():.0f} km/h - secure stages and banners."))
    if not alerts:
        alerts.append(Alert("info", "All clear", "No campus advisories in the next six hours."))
    return alerts


def briefing(df: pd.DataFrame, now: pd.Series, now_ts: pd.Timestamp, prof: Profile) -> dict:
    """Headline + paragraph + best upcoming outdoor window."""
    scored = compute_scores(df, prof)
    s = compute_scores(pd.DataFrame([now], index=[now_ts]), prof).iloc[0]
    label, col, head = pulse_band(s.pulse)
    aq_label, _ = aqi_band(now.aqi)
    pm_x = now.pm25 / WHO["pm25"]
    parts = [f"Air is {aq_label.lower()} (AQI {now.aqi:.0f}, PM2.5 at {pm_x:.1f}x the WHO guideline).",
             f"It feels like {now.feels:.0f} C with {now.rh:.0f}% humidity."]
    if now.is_day and now.uv >= 3:
        parts.append(f"UV is {uv_band(now.uv)[0].lower()} at {now.uv:.0f}.")
    elif not now.is_day:
        parts.append("It is after dark, so UV is not a factor.")
    if prof.key == "asthma" and now.aqi >= 75:
        parts.append("For asthma or allergies, keep an inhaler handy and prefer indoor options.")
    if prof.key == "heat" and s.wbgt >= 26:
        parts.append("As you are heat-sensitive, plan outdoor time before 09:00 or after 17:00.")
    win = best_windows(scored["pulse"], 2, now_ts, n=1)
    best = win[0] if win else None
    if best:
        day = "today" if best["start"].date() == now_ts.date() else (
            "tomorrow" if (best["start"].date() - now_ts.date()).days == 1 else f"{best['start']:%a}")
        parts.append(f"Best outdoor window ahead: {day} {best['start']:%H:%M}-{best['end']:%H:%M} (Pulse {best['score']:.0f}).")
    return {"label": label, "colour": col, "headline": head, "pulse": float(s.pulse), "subs": s[["air", "heat", "sun", "sky"]].to_dict(),
            "wbgt": float(s.wbgt), "text": " ".join(parts), "best": best}


# --------------------------------------------------------------------------
# Microclimate per zone (modelled)
# --------------------------------------------------------------------------
def crowd_level(zone: Zone, when: pd.Timestamp) -> float:
    """Modelled footfall 0..100 from a typical weekday curve (not a live sensor feed)."""
    h = when.hour + when.minute / 60
    lvl = 0.04 + sum(a * np.exp(-((h - c) / w) ** 2) for c, w, a in zone.peaks)
    dow = when.day_of_week
    lvl *= {5: 0.55, 6: 0.15}.get(dow, 1.0)
    jitter = 0.04 * np.sin(when.minute * 0.7 + len(zone.key) * 1.9)
    return float(np.clip((lvl + jitter) * 100, 2, 100))


def _smooth(x: float, a: float, b: float) -> float:
    t = float(np.clip((x - a) / (b - a), 0, 1))
    return t * t * (3 - 2 * t)


def presence(when: pd.Timestamp) -> float:
    """Share of the campus population on site (0..1): residents overnight, everyone mid-day."""
    h = when.hour + when.minute / 60
    dow = when.day_of_week
    day = _smooth(h, 7.3, 9.6) * (1 - _smooth(h, 16.2, 18.8))
    academic = {5: 0.5, 6: 0.04}.get(dow, 1.0)
    return float(np.clip(0.07 + 0.93 * day * academic, 0.02, 1.0))


def zone_people(when: pd.Timestamp, population: int) -> dict[str, int]:
    """Spread the people on site across zones, weighted by each zone's activity curve and capacity."""
    w = {z.key: z.capacity * crowd_level(z, when) for z in ZONES}
    tot = sum(w.values()) or 1.0
    on_site = population * presence(when)
    return {k: int(on_site * v / tot) for k, v in w.items()}


def zone_states(row: pd.Series, prof: Profile, when: pd.Timestamp, population: int) -> list[dict]:
    ppl = zone_people(when, population)
    return [zone_state(z, row, prof, when, ppl[z.key]) for z in ZONES]


def zone_state(zone: Zone, row: pd.Series, prof: Profile, when: pd.Timestamp, people: int) -> dict:
    r = row.copy()
    sun = float(np.clip(r.sw / 700.0, 0, 1))
    if zone.kind == "indoor_ac":
        r["aqi"] = r.aqi * 0.35
        r["temp"], r["feels"], r["rh"] = 24.5, 24.5, 50.0
        r["sw"], r["uv"], r["rain_prob"], r["precip"], r["wcode"], r["gust"] = 0, 0, 0, 0, 0, 0
    elif zone.kind == "indoor_nv":
        r["aqi"] = r.aqi * 0.6
        r["temp"] = r.temp + 1.2
        r["feels"] = r.feels + 1.2
        r["sw"], r["uv"], r["rain_prob"], r["precip"], r["wcode"], r["gust"] = 0, 0, 0, 0, 0, 0
    else:
        exposure = 1 + 0.35 * zone.road - 0.18 * zone.green
        if zone.kind == "semi":
            exposure *= 0.85
        r["aqi"] = r.aqi * exposure
        shade_cool = 2.8 * zone.shade * sun
        green_cool = 1.2 * zone.green
        paved_heat = 0.9 * (1 - zone.green) * (1 - zone.shade) * sun
        dt = -shade_cool - green_cool + paved_heat
        r["temp"] = r.temp + dt
        r["feels"] = r.feels + dt
        r["sw"] = r.sw * (1 - 0.75 * zone.shade)
        r["uv"] = r.uv * (1 - 0.65 * zone.shade)
        if zone.kind == "semi":
            r["rain_prob"] *= 0.25
            r["precip"] = 0
            r["gust"] *= 0.5
    one = compute_scores(pd.DataFrame([r], index=[when]), prof).iloc[0]
    crowd = float(min(100.0, 100.0 * people / zone.capacity))
    return {"zone": zone, "aqi": float(r.aqi), "temp": float(r.temp), "wbgt": float(one.wbgt),
            "comfort": float(one.pulse), "crowd": crowd, "people": int(people)}


# --------------------------------------------------------------------------
# What-if scenarios (stress-test the advisor)
# --------------------------------------------------------------------------
SCENARIOS = {
    "live": "Live conditions",
    "smog": "Winter smog episode",
    "heat": "Summer heatwave",
    "storm": "Monsoon thunderstorm",
    "perfect": "Crisp clear morning",
}


def apply_scenario(df: pd.DataFrame, scenario: str) -> pd.DataFrame:
    d = df.copy()
    if scenario == "smog":
        d["pm25"] = d.pm25 * 3.4 + 40
        d["pm10"] = d.pm10 * 3.0 + 60
        d["no2"] = d.no2 * 2.0 + 15
        d["aqi"] = np.interp(d.pm25, [0, 12, 35.4, 55.4, 150.4, 250.4, 500], [0, 50, 100, 150, 200, 300, 500])
        d["temp"] -= 2.5
        d["feels"] -= 3
        d["vis"] = np.clip(d.vis * 0.25, 500, None)
    elif scenario == "heat":
        d["temp"] += 9
        d["feels"] += 11
        d["rh"] = np.clip(d.rh - 18, 20, 100)
        d["uv"] = np.where(d.uv > 0, np.clip(d.uv * 1.35 + 1.5, 0, 13), 0)
        d["sw"] = d.sw * 1.15
        d["rain_prob"] = np.clip(d.rain_prob * 0.2, 0, 100)
        d["precip"] = 0.0
        d["wcode"] = 0
    elif scenario == "storm":
        h = d.index.hour
        wet = (h >= 14) & (h <= 20)
        d["rain_prob"] = np.where(wet, 92, np.clip(d.rain_prob + 35, 0, 100))
        d["precip"] = np.where(wet, 4.2, 0.4)
        d["wcode"] = np.where(wet, 95, 63)
        d["gust"] = np.where(wet, 58, d.gust + 8)
        d["cloud"] = 95
        d["uv"] = d.uv * 0.3
        d["sw"] = d.sw * 0.3
        d["temp"] -= 4
        d["feels"] -= 3
        d["pm25"] = d.pm25 * 0.5
        d["aqi"] = d.aqi * 0.55
    elif scenario == "perfect":
        d["pm25"] = np.clip(d.pm25 * 0.25, 3, 11)
        d["aqi"] = np.interp(d.pm25, [0, 12, 35.4], [0, 50, 100]) * 0.9
        d["temp"] = d.temp.clip(upper=27) - 1
        d["feels"] = d.feels.clip(upper=27) - 1
        d["rh"] = d.rh.clip(upper=65)
        d["uv"] = d.uv.clip(upper=5)
        d["rain_prob"] = 3.0
        d["precip"] = 0.0
        d["wcode"] = 0
        d["gust"] = d.gust.clip(upper=18)
    return d
