"""End-to-end smoke tests: run the real Streamlit script and fail on any exception."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from campuspulse.data import live
from campuspulse.data.reference import ACTIVITIES, CAMPUSES, PROFILES
from campuspulse.core.engine import SCENARIOS

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture()
def app(monkeypatch, tmp_path):
    # offline + deterministic: the simulator stands in for the API
    monkeypatch.setattr(live, "_fetch_live", lambda *a: (_ for _ in ()).throw(RuntimeError("offline")))
    monkeypatch.setattr(live, "CACHE_DIR", tmp_path / "none")
    live.clear_cache()
    return AppTest.from_file(APP, default_timeout=120).run()


def _ok(at):
    assert not at.exception, at.exception[0].value


def _sb(at, label):
    return next(s for s in at.selectbox if s.label == label)


def test_first_load(app):
    _ok(app)
    assert len(app.tabs) == 7


@pytest.mark.parametrize("theme", ["Dark", "Light"])
@pytest.mark.parametrize("profile", list(PROFILES))
def test_theme_and_profile(app, theme, profile):
    app.session_state["theme_mode"] = theme
    app.session_state["profile_pick"] = profile
    app.run()
    _ok(app)


@pytest.mark.parametrize("activity", list(ACTIVITIES))
def test_every_activity(app, activity):
    app.session_state["act_pick"] = activity
    app.run()
    _ok(app)


def test_every_scenario_and_campus(app):
    for i in range(len(SCENARIOS)):
        _sb(app, "What-if scenario").select_index(i).run()
        _ok(app)
    for i in range(len(CAMPUSES)):
        _sb(app, "Campus").select_index(i).run()
        _ok(app)


def test_time_travel_range(app):
    app.toggle[0].set_value(True).run()
    slider = next(s for s in app.slider if s.label == "Hours from now")
    for v in (-12, 0, 18, 60):
        slider.set_value(v).run()
        _ok(app)


def test_critical_alert_toast(app):
    _sb(app, "What-if scenario").select_index(1).run()      # smog
    assert any("air quality" in t.value.lower() for t in app.toast)
