import pandas as pd

from campuspulse.core import timetable as T


def test_sample_parses_cleanly():
    clean, problems = T.parse(T.SAMPLE)
    assert not problems and len(clean) == len(T.SAMPLE)


def test_bad_rows_are_reported_not_raised():
    bad = pd.DataFrame({"Day": ["Funday", "Mon", "Tue"], "Start": ["9", "25:00", "10:00"], "End": ["10", "11", "09:00"]})
    clean, problems = T.parse(bad)
    assert clean.empty and len(problems) == 3


def test_missing_columns_message():
    _, problems = T.parse(pd.DataFrame({"foo": [1]}))
    assert "Missing column" in problems[0]


def test_time_formats():
    assert T._mins("9:30") == 570 and T._mins("0930") == 570 and T._mins("2:15 pm") == 855 and T._mins("nope") is None


def test_free_gaps_skip_short_and_past():
    clean, _ = T.parse(T.SAMPLE)
    monday = pd.Timestamp("2026-11-30 08:00")
    gaps = T.free_gaps(clean, monday, days=1, min_len=30)
    assert [g["minutes"] for g in gaps] == [135]            # the 15-minute gap is ignored
    later = T.free_gaps(clean, pd.Timestamp("2026-11-30 12:00"), days=1)
    assert later[0]["start"] == pd.Timestamp("2026-11-30 12:00")   # in-progress gap is trimmed to now
