"""Timetable import: parse a student's class schedule and find free periods in the forecast window."""
from __future__ import annotations

import re

import pandas as pd

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SAMPLE = pd.DataFrame([
    ("Mon", "09:00", "10:00", "Data Structures"), ("Mon", "10:15", "11:15", "Statistics"), ("Mon", "13:30", "15:30", "Python Lab"),
    ("Tue", "08:30", "09:30", "Economics"), ("Tue", "11:30", "12:30", "Communication Skills"), ("Tue", "15:00", "16:00", "Elective"),
    ("Wed", "09:30", "11:30", "DBMS Lab"), ("Wed", "14:00", "15:00", "Statistics"),
    ("Thu", "09:00", "10:00", "Data Structures"), ("Thu", "12:00", "13:00", "Economics"), ("Thu", "16:00", "17:00", "Seminar"),
    ("Fri", "10:00", "11:00", "Elective"), ("Fri", "14:30", "16:30", "Python Lab"),
    ("Sat", "09:00", "11:00", "Workshop"),
], columns=["Day", "Start", "End", "Course"])


def _mins(text) -> int | None:
    s = str(text).strip().lower().replace(".", ":")
    m = re.fullmatch(r"(\d{1,2})(?::?(\d{2}))?\s*(am|pm)?", s)
    if not m:
        return None
    h, mm, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    return h * 60 + mm if h < 24 and mm < 60 else None


def parse(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Return (clean frame with day index + minute columns, human-readable problems)."""
    problems: list[str] = []
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in ("day", "start", "end") if c not in df.columns]
    if missing:
        return pd.DataFrame(columns=["dow", "s", "e", "course"]), [f"Missing column(s): {', '.join(missing)}. Expected Day, Start, End, Course."]
    rows = []
    for i, r in df.iterrows():
        if pd.isna(r["day"]) and pd.isna(r["start"]) and pd.isna(r["end"]):
            continue
        d = str(r["day"]).strip()[:3].title()
        s, e = _mins(r["start"]), _mins(r["end"])
        if d not in DAYS:
            problems.append(f"Row {i + 1}: unknown day '{r['day']}'.")
        elif s is None or e is None:
            problems.append(f"Row {i + 1}: could not read the times '{r['start']}' - '{r['end']}'.")
        elif e <= s:
            problems.append(f"Row {i + 1}: end time must be after start time.")
        else:
            rows.append((DAYS.index(d), s, e, str(r.get("course", "") if "course" in df.columns and not pd.isna(r.get("course")) else "Class")))
    return pd.DataFrame(rows, columns=["dow", "s", "e", "course"]), problems


def free_gaps(tt: pd.DataFrame, now: pd.Timestamp, days: int = 3, min_len: int = 30) -> list[dict]:
    """Gaps between consecutive classes on each upcoming day (only those still ahead of `now`)."""
    out: list[dict] = []
    for k in range(days):
        date = (now + pd.Timedelta(days=k)).normalize()
        day = tt[tt.dow == date.day_of_week].sort_values("s")
        for (_, a), (_, b) in zip(day.iloc[:-1].iterrows(), day.iloc[1:].iterrows()):
            if b.s - a.e < min_len:
                continue
            start, end = date + pd.Timedelta(minutes=int(a.e)), date + pd.Timedelta(minutes=int(b.s))
            if end <= now:
                continue
            start = max(start, now)
            if (end - start).total_seconds() / 60 >= min_len:
                out.append(dict(start=start, end=end, minutes=int((end - start).total_seconds() // 60), after=a.course, before=b.course))
    return out
