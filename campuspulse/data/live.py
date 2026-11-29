"""Live data layer for CampusPulse.

Sources (both free, no API key):
  * Open-Meteo Forecast API      -> weather, UV, solar radiation, precipitation
  * Open-Meteo Air-Quality API   -> US AQI, PM2.5, PM10, O3, NO2, SO2, CO, dust (CAMS model)

Resilience: live -> in-memory TTL cache -> last good copy on disk -> physically
plausible simulation. The source is always reported so the UI can be honest.
"""
from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

IST = ZoneInfo("Asia/Kolkata")
CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache"      # <project>/.cache
LIVE_TTL = 300          # seconds a successful fetch is reused
FAIL_TTL = 45           # seconds before retrying after a failed fetch

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

W_VARS = ["temperature_2m", "relative_humidity_2m", "apparent_temperature", "precipitation_probability",
          "precipitation", "weather_code", "cloud_cover", "wind_speed_10m", "wind_gusts_10m", "uv_index",
          "is_day", "visibility", "shortwave_radiation"]
W_CUR = ["temperature_2m", "relative_humidity_2m", "apparent_temperature", "is_day", "precipitation",
         "weather_code", "cloud_cover", "wind_speed_10m", "wind_gusts_10m", "uv_index", "shortwave_radiation"]
A_VARS = ["us_aqi", "pm2_5", "pm10", "ozone", "nitrogen_dioxide", "sulphur_dioxide", "carbon_monoxide", "dust"]

RENAME = {
    "temperature_2m": "temp", "relative_humidity_2m": "rh", "apparent_temperature": "feels",
    "precipitation_probability": "rain_prob", "precipitation": "precip", "weather_code": "wcode",
    "cloud_cover": "cloud", "wind_speed_10m": "wind", "wind_gusts_10m": "gust", "uv_index": "uv",
    "visibility": "vis", "shortwave_radiation": "sw", "us_aqi": "aqi", "pm2_5": "pm25",
    "ozone": "o3", "nitrogen_dioxide": "no2", "sulphur_dioxide": "so2", "carbon_monoxide": "co",
}
NUMERIC = ["temp", "rh", "feels", "rain_prob", "precip", "wcode", "cloud", "wind", "gust", "uv", "is_day",
           "vis", "sw", "aqi", "pm25", "pm10", "o3", "no2", "so2", "co", "dust"]


def now_ist() -> datetime:
    return datetime.now(IST).replace(tzinfo=None)


@dataclass
class CampusData:
    name: str
    lat: float
    lon: float
    df: pd.DataFrame                      # hourly, index = naive IST timestamps
    current: dict                         # latest observation block (may be partial)
    source: str                           # live | cached | simulated | scenario
    fetched_at: datetime
    note: str = ""
    extras: dict = field(default_factory=dict)

    @property
    def now_ts(self) -> pd.Timestamp:
        """'Now' - the real clock, unless the dashboard is time-travelling (extras['view_ts'])."""
        return self.extras.get("view_ts") or pd.Timestamp(now_ist()).floor("h")

    def now_row(self) -> pd.Series:
        """The 'right now' observation: hourly row overridden by 15-min current values."""
        idx = self.df.index.get_indexer([self.now_ts], method="nearest")[0]
        row = self.df.iloc[idx].copy()
        for k, v in self.current.items():
            if k in row.index and v is not None and not (isinstance(v, float) and np.isnan(v)):
                row[k] = v
        return row


# --------------------------------------------------------------------------
# HTTP + parsing
# --------------------------------------------------------------------------
def _get_json(url: str, params: dict, tries: int = 2, timeout: int = 10) -> dict:
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=timeout,
                             headers={"User-Agent": "CampusPulse-student-project/1.0"})
            r.raise_for_status()
            js = r.json()
            if isinstance(js, dict) and js.get("error"):
                raise RuntimeError(js.get("reason", "API error"))
            return js
        except Exception as exc:  # noqa: BLE001 - we want every failure to fall through
            last = exc
            time.sleep(0.4 * (i + 1))
    raise RuntimeError(f"request failed: {last}")


def _fetch_live(lat: float, lon: float) -> tuple[dict, dict]:
    base = dict(latitude=lat, longitude=lon, timezone="Asia/Kolkata", past_days=1, forecast_days=4)
    with ThreadPoolExecutor(max_workers=2) as ex:
        fw = ex.submit(_get_json, WEATHER_URL, {**base, "hourly": ",".join(W_VARS), "current": ",".join(W_CUR)})
        fa = ex.submit(_get_json, AIR_URL, {**base, "hourly": ",".join(A_VARS), "current": ",".join(A_VARS)})
        return fw.result(), fa.result()


def _parse(w: dict, a: dict) -> tuple[pd.DataFrame, dict]:
    hw = pd.DataFrame(w["hourly"])
    ha = pd.DataFrame(a["hourly"])
    hw["time"] = pd.to_datetime(hw["time"])
    ha["time"] = pd.to_datetime(ha["time"])
    df = hw.merge(ha, on="time", how="left").rename(columns=RENAME).set_index("time").sort_index()
    for c in NUMERIC:
        if c not in df.columns:
            df[c] = np.nan
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.interpolate(limit=6, limit_direction="both")
    df[["uv", "sw", "precip", "rain_prob"]] = df[["uv", "sw", "precip", "rain_prob"]].fillna(0)
    df["wcode"] = df["wcode"].fillna(0)
    df["is_day"] = df["is_day"].fillna(0)
    df = df.ffill().bfill()
    cur = {}
    for src in (w.get("current", {}), a.get("current", {})):
        for k, v in src.items():
            if k in ("time", "interval"):
                continue
            cur[RENAME.get(k, k)] = v
    return df[NUMERIC], cur


# --------------------------------------------------------------------------
# Offline simulation (used only if there is no network *and* no disk cache)
# --------------------------------------------------------------------------
def simulate(lat: float, lon: float) -> tuple[pd.DataFrame, dict]:
    seed = int(abs(lat * 1000) + abs(lon * 100)) % 10_000
    rng = np.random.default_rng(seed)
    start = pd.Timestamp(now_ist()).floor("D") - pd.Timedelta(days=1)
    idx = pd.date_range(start, periods=24 * 5, freq="h")
    h = idx.hour.values + idx.minute.values / 60
    north = lat > 20
    base_t = 17 if north else 24
    temp = base_t + 7 * np.sin((h - 9) * np.pi / 12) + rng.normal(0, 0.4, len(idx))
    rh = np.clip(78 - 28 * np.sin((h - 9) * np.pi / 12) + rng.normal(0, 3, len(idx)), 25, 98)
    sw = np.clip(900 * np.sin((h - 6) * np.pi / 12), 0, None) * (0.8 + 0.2 * rng.random(len(idx)))
    uv = np.clip(10.5 * np.sin((h - 6) * np.pi / 12), 0, None) * (0.85 if north else 1.0)
    traffic = np.exp(-((h - 9) / 2.0) ** 2) + 0.9 * np.exp(-((h - 18.5) / 2.2) ** 2)
    pm25 = (95 if north else 24) * (0.55 + 0.5 * traffic) + rng.normal(0, 3, len(idx))
    pm25 = np.clip(pm25, 4, None)
    aqi = np.interp(pm25, [0, 12, 35.4, 55.4, 150.4, 250.4, 500], [0, 50, 100, 150, 200, 300, 500])
    rain_prob = np.clip(18 + 25 * np.sin((h - 13) * np.pi / 12) + rng.normal(0, 6, len(idx)), 0, 100)
    df = pd.DataFrame({
        "temp": temp, "rh": rh, "feels": temp + (rh - 50) * 0.04, "rain_prob": rain_prob,
        "precip": np.where(rain_prob > 70, 0.6, 0.0), "wcode": np.where(rain_prob > 70, 61, 1),
        "cloud": np.clip(rain_prob + rng.normal(0, 10, len(idx)), 0, 100), "wind": 9 + 4 * rng.random(len(idx)),
        "gust": 20 + 9 * rng.random(len(idx)), "uv": uv, "is_day": ((h >= 6) & (h < 18)).astype(int),
        "vis": 12000.0 + 0 * h, "sw": sw, "aqi": aqi, "pm25": pm25, "pm10": pm25 * 1.35,
        "o3": 40 + 45 * np.clip(np.sin((h - 8) * np.pi / 12), 0, None), "no2": 10 + 24 * traffic,
        "so2": 6 + 2 * rng.random(len(idx)), "co": 280 + 280 * traffic, "dust": 3 + 4 * rng.random(len(idx)),
    }, index=idx).round(2)
    return df, {}


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------
_MEM: dict[tuple, tuple[float, CampusData]] = {}
_LOCK = threading.Lock()


def _disk_path(lat: float, lon: float) -> Path:
    return CACHE_DIR / f"om_{lat:.3f}_{lon:.3f}.json"


def _save_disk(lat: float, lon: float, w: dict, a: dict) -> None:
    try:
        CACHE_DIR.mkdir(exist_ok=True)
        _disk_path(lat, lon).write_text(json.dumps({"saved": time.time(), "w": w, "a": a}))
    except OSError:
        pass


def _load_disk(lat: float, lon: float):
    try:
        blob = json.loads(_disk_path(lat, lon).read_text())
        return blob["w"], blob["a"], datetime.fromtimestamp(blob["saved"], IST).replace(tzinfo=None)
    except Exception:  # noqa: BLE001
        return None


def get_campus_data(name: str, lat: float, lon: float, force: bool = False) -> CampusData:
    key = (round(lat, 3), round(lon, 3))
    with _LOCK:
        hit = _MEM.get(key)
        if hit and not force and hit[0] > time.time():
            return hit[1]
    try:
        w, a = _fetch_live(lat, lon)
        df, cur = _parse(w, a)
        data = CampusData(name, lat, lon, df, cur, "live", now_ist(),
                          "Open-Meteo forecast + CAMS air-quality model")
        _save_disk(lat, lon, w, a)
        ttl = LIVE_TTL
    except Exception as exc:  # noqa: BLE001
        disk = _load_disk(lat, lon)
        if disk:
            try:
                df, cur = _parse(disk[0], disk[1])
                data = CampusData(name, lat, lon, df, cur, "cached", disk[2],
                                  f"Network unavailable - showing last good data from {disk[2]:%d %b %H:%M}")
            except Exception:  # noqa: BLE001
                df, cur = simulate(lat, lon)
                data = CampusData(name, lat, lon, df, cur, "simulated", now_ist(), f"Offline simulation ({exc})")
        else:
            df, cur = simulate(lat, lon)
            data = CampusData(name, lat, lon, df, cur, "simulated", now_ist(),
                              "Offline simulation - no network and no cached copy")
        ttl = FAIL_TTL
    with _LOCK:
        _MEM[key] = (time.time() + ttl, data)
    return data


def get_many(campuses: dict[str, dict]) -> dict[str, CampusData]:
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = {n: ex.submit(get_campus_data, n, c["lat"], c["lon"]) for n, c in campuses.items()}
        return {n: f.result() for n, f in futs.items()}


def clear_cache() -> None:
    with _LOCK:
        _MEM.clear()


def seconds_until_refresh(lat: float, lon: float) -> int:
    hit = _MEM.get((round(lat, 3), round(lon, 3)))
    return max(0, int(hit[0] - time.time())) if hit else 0
