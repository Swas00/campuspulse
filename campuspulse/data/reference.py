"""Static reference data for CampusPulse: campuses, indicative on-campus zones,
activity profiles and health profiles.

Coordinates are approximate (campus centroids) and the zone layout is
*indicative* - replace the offsets with surveyed values if you have them.
"""
from __future__ import annotations

from dataclasses import dataclass

# --------------------------------------------------------------------------
# Campuses of CHRIST (Deemed to be University)
# --------------------------------------------------------------------------
CAMPUSES: dict[str, dict] = {
    "Central Campus · Hosur Road": dict(lat=12.9346, lon=77.6065, city="Bengaluru", short="Central", population=14000),
    "Bannerghatta Road Campus": dict(lat=12.8648, lon=77.6007, city="Bengaluru", short="Bannerghatta", population=4500),
    "Kengeri Campus": dict(lat=12.8630, lon=77.4360, city="Bengaluru", short="Kengeri", population=5000),
    "Yeshwanthpur Campus": dict(lat=13.0262, lon=77.5400, city="Bengaluru", short="Yeshwanthpur", population=4000),
    "Delhi NCR Campus · Ghaziabad": dict(lat=28.7135, lon=77.4570, city="Ghaziabad", short="Delhi NCR", population=4000),
}
# population = approx. people on campus on a busy weekday. Central (14,000) is the figure supplied;
# the others are placeholder estimates - edit them.
DEFAULT_CAMPUS = "Central Campus · Hosur Road"


# --------------------------------------------------------------------------
# Zones: offsets are metres east / north of the campus centroid.
#   kind        outdoor | semi | indoor_ac | indoor_nv (naturally ventilated)
#   shade       0..1 canopy / roof shading from direct sun
#   green       0..1 vegetation cover (cools the air, scrubs a little PM)
#   road        0..1 proximity to heavy traffic (adds PM / NO2 exposure)
#   peaks       list of (hour, width_h, amplitude) typical weekday footfall
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Zone:
    key: str
    name: str
    kind: str
    dx: float
    dy: float
    shade: float
    green: float
    road: float
    capacity: int
    peaks: tuple
    blurb: str


ZONES: list[Zone] = [
    Zone("main", "Academic Blocks", "indoor_nv", -40, 55, 1.0, 0.2, 0.25, 6500,
         ((9.5, 1.4, 0.75), (13.0, 2.2, 0.85), (15.2, 1.2, 0.45)), "Lecture halls and corridors"),
    Zone("library", "Central Library", "indoor_ac", 55, 70, 1.0, 0.3, 0.1, 2200,
         ((11.0, 2.0, 0.55), (15.0, 3.0, 0.8), (19.0, 1.6, 0.35)), "Air-conditioned reading halls"),
    Zone("food", "Food Court", "semi", 10, -10, 0.7, 0.2, 0.2, 2200,
         ((10.6, 0.6, 0.55), (13.2, 1.0, 1.0), (16.4, 0.7, 0.5)), "Covered, open-sided seating"),
    Zone("ground", "Sports Ground", "outdoor", 120, -60, 0.05, 0.55, 0.2, 900,
         ((6.6, 1.0, 0.7), (17.2, 1.5, 0.95), (18.8, 1.0, 0.6)), "Football / athletics ground"),
    Zone("courts", "Basketball & Tennis Courts", "outdoor", 75, -115, 0.12, 0.15, 0.35, 420,
         ((7.0, 0.9, 0.45), (16.8, 1.4, 0.85), (19.0, 1.0, 0.55)), "Hard-surface outdoor courts"),
    Zone("amphi", "Open Amphitheatre", "outdoor", -95, -20, 0.2, 0.4, 0.15, 1100,
         ((12.5, 1.2, 0.3), (16.0, 1.8, 0.55)), "Open-air events and rehearsals"),
    Zone("lawns", "Hostel Lawns", "outdoor", -135, -95, 0.6, 0.9, 0.1, 700,
         ((7.4, 1.0, 0.3), (18.0, 2.0, 0.65), (21.0, 2.0, 0.55)), "Shaded lawns, trees"),
    Zone("gate", "Main Gate & Road Frontage", "outdoor", 0, 135, 0.2, 0.1, 1.0, 2200,
         ((8.6, 0.9, 0.95), (17.0, 1.1, 0.85)), "Arrival / departure on the main road"),
    Zone("convo", "Convention Centre", "indoor_ac", 125, 55, 1.0, 0.1, 0.2, 2500,
         ((11.0, 2.0, 0.35), (15.0, 2.5, 0.4)), "Air-conditioned auditorium"),
]


# --------------------------------------------------------------------------
# Activities. Sensitivities scale the penalty each hazard applies.
#   intensity  breathing / exertion level (0.5 .. 3)
#   dark       fixed penalty (points) when it is after dark
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Activity:
    key: str
    name: str
    outdoor: bool
    intensity: float
    heat: float
    uv: float
    rain: float
    wind: float
    dark: float
    blurb: str


ACTIVITIES: dict[str, Activity] = {a.key: a for a in [
    Activity("run", "Running / jogging", True, 3.0, 1.0, 0.9, 0.9, 0.3, 14, "Track or campus loop"),
    Activity("football", "Football", True, 3.0, 1.05, 0.9, 1.0, 0.3, 18, "Ground play, full intensity"),
    Activity("basketball", "Basketball", True, 3.0, 1.0, 0.8, 1.0, 0.5, 14, "Outdoor courts"),
    Activity("cricket", "Cricket nets", True, 2.0, 0.9, 0.9, 1.1, 0.4, 35, "Nets and practice pitch"),
    Activity("cycle", "Cycling the campus loop", True, 2.0, 0.85, 0.7, 1.0, 1.0, 20, "Steady-pace riding"),
    Activity("walk", "Brisk walk", True, 1.0, 0.7, 0.7, 0.8, 0.3, 8, "Between blocks or around the lawns"),
    Activity("yoga", "Yoga on the lawn", True, 1.0, 0.6, 0.6, 1.0, 0.4, 25, "Light, mostly static"),
    Activity("study", "Lawn study session", True, 0.5, 0.6, 0.8, 1.2, 0.8, 30, "Books, laptops, picnic"),
    Activity("event", "Open-air event", True, 1.0, 0.7, 0.8, 1.5, 0.9, 0, "Fests, rehearsals, assemblies"),
    Activity("badminton", "Badminton hall", False, 2.0, 0.3, 0.0, 0.1, 0.0, 0, "Indoor, ventilated hall"),
    Activity("gym", "Gym / indoor training", False, 2.0, 0.25, 0.0, 0.1, 0.0, 0, "Indoor, air-conditioned"),
]}
DEFAULT_ACTIVITY = "run"


# --------------------------------------------------------------------------
# Health profiles
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Profile:
    key: str
    name: str
    aqi: float
    heat: float
    uv: float
    blurb: str


PROFILES: dict[str, Profile] = {p.key: p for p in [
    Profile("general", "Everyone", 1.0, 1.0, 1.0, "Standard thresholds for healthy adults"),
    Profile("asthma", "Asthma / allergy", 1.45, 1.0, 1.0, "Tighter air-quality limits"),
    Profile("heat", "Heat-sensitive", 1.0, 1.35, 1.2, "Tighter heat and sun limits"),
    Profile("athlete", "Training athlete", 0.9, 0.9, 0.9, "Accepts a little more load"),
]}
DEFAULT_PROFILE = "general"

# Scenario simulator keys live in engine.py (they transform live data).

# Zones that make sense as somewhere to spend a break (not lecture halls or the road).
LEISURE = {"library", "food", "ground", "courts", "amphi", "lawns"}
