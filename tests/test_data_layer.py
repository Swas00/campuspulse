import pandas as pd

from campuspulse.data import live


def test_simulation_is_complete_and_hourly():
    df, _ = live.simulate(28.7, 77.4)
    assert not df.isna().any().any()
    assert (df.index[1] - df.index[0]) == pd.Timedelta(hours=1)
    assert set(live.NUMERIC) <= set(df.columns)


def test_falls_back_to_simulation_without_network_or_cache(monkeypatch, tmp_path):
    def boom(*a, **k):
        raise RuntimeError("offline")
    monkeypatch.setattr(live, "_fetch_live", boom)
    monkeypatch.setattr(live, "CACHE_DIR", tmp_path / "none")
    live.clear_cache()
    d = live.get_campus_data("t", 12.0, 77.0)
    assert d.source == "simulated" and not d.df.empty
    assert isinstance(d.now_row(), pd.Series)


def test_time_travel_hook_moves_now(monkeypatch, tmp_path):
    monkeypatch.setattr(live, "_fetch_live", lambda *a: (_ for _ in ()).throw(RuntimeError()))
    monkeypatch.setattr(live, "CACHE_DIR", tmp_path / "none")
    live.clear_cache()
    d = live.get_campus_data("t", 12.1, 77.1)
    target = d.df.index[40]
    d.extras["view_ts"] = target
    assert d.now_ts == target
