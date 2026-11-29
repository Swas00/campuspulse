import pandas as pd
import pytest

from campuspulse.core import engine as E
from campuspulse.data.live import simulate
from campuspulse.data.reference import ACTIVITIES, PROFILES, ZONES


@pytest.fixture(scope="module")
def sim():
    df, _ = simulate(12.9346, 77.6065)
    return df


def test_aqi_and_pulse_bands():
    assert E.aqi_band(42)[0] == "Good"
    assert E.aqi_band(180)[0] == "Unhealthy"
    assert E.pulse_band(95)[0] == "Prime"
    assert E.pulse_band(10)[0] == "Severe"


def test_worse_air_lowers_pulse(sim):
    clean, dirty = sim.copy(), sim.copy()
    clean["aqi"], dirty["aqi"] = 30.0, 220.0
    p = PROFILES["general"]
    assert E.compute_scores(dirty, p).pulse.mean() < E.compute_scores(clean, p).pulse.mean() - 20


def test_asthma_profile_is_stricter(sim):
    d = sim.copy()
    d["aqi"] = 110.0
    gen = E.compute_scores(d, PROFILES["general"]).pulse.mean()
    asth = E.compute_scores(d, PROFILES["asthma"]).pulse.mean()
    assert asth < gen


def test_indoor_activity_ignores_uv_and_rain(sim):
    d = sim.copy()
    d["uv"], d["rain_prob"] = 11.0, 100.0
    scored = E.compute_scores(d, PROFILES["general"])
    pen = E.activity_penalties(scored, ACTIVITIES["gym"], PROFILES["general"])
    assert pen["uv"].max() == 0 and pen["wind"].max() == 0


def test_scores_are_bounded(sim):
    acts = E.all_activity_scores(E.compute_scores(sim, PROFILES["general"]), PROFILES["general"])
    assert acts.to_numpy().min() >= 0 and acts.to_numpy().max() <= 100


def test_scenarios_move_the_right_way(sim):
    smog = E.apply_scenario(sim, "smog")
    assert smog.aqi.mean() > sim.aqi.mean() * 1.5
    heat = E.apply_scenario(sim, "heat")
    assert heat.temp.mean() > sim.temp.mean() + 5
    assert E.apply_scenario(sim, "live").equals(sim)


def test_best_windows_do_not_overlap(sim):
    scored = E.compute_scores(sim, PROFILES["general"])
    start = scored.index[30]
    wins = E.best_windows(scored.pulse, 2, start, n=3)
    assert len(wins) == 3
    for a, b in zip(wins, wins[1:]):
        assert abs((a["start"] - b["start"]).total_seconds()) >= 2 * 3600


def test_hydration_is_capped():
    assert E.hydration_plan(40, 3, 1)["rate_ml_h"] <= 1400


def test_footfall_matches_population():
    weekday_noon = pd.Timestamp("2026-11-30 12:00")      # a Monday
    assert abs(sum(E.zone_people(weekday_noon, 14000).values()) - 14000) < 100
    night = pd.Timestamp("2026-11-30 03:00")
    assert sum(E.zone_people(night, 14000).values()) < 14000 * 0.1
    assert E.presence(pd.Timestamp("2026-11-29 12:00")) < 0.2       # Sunday


def test_zone_states_cover_every_zone(sim):
    row = sim.iloc[40]
    states = E.zone_states(row, PROFILES["general"], sim.index[40], 14000)
    assert len(states) == len(ZONES)
    ac = next(s for s in states if s["zone"].key == "library")
    out = next(s for s in states if s["zone"].key == "gate")
    assert ac["aqi"] < out["aqi"]


def test_heat_profile_briefing_does_not_crash(sim):
    """Regression: briefing() once read .wbgt from the raw row."""
    ts = sim.index[36]
    out = E.briefing(sim, sim.loc[ts], ts, PROFILES["heat"])
    assert 0 <= out["pulse"] <= 100 and out["text"]
