"""
Shar Parivartan Engine — Planetary Node-Crossing (Ecliptic Latitude) Detection.

Tracks when each planet (graha) crosses its own orbital node, i.e. its
ECLIPTIC LATITUDE changes from North to South or vice versa (latitude = 0
is the literal definition of a node — where a body's orbital plane crosses
the ecliptic). This was originally implemented using equatorial DECLINATION
instead, which is a different quantity driven by Earth's axial tilt, not
the body's own orbital inclination — that gave systematically wrong crossing
dates (verified against a real ephemeris: the notes/reference table show the
Moon crossing between Aug 13-14, but the declination-based calculation found
the next crossing on Aug 29 instead — nearly two weeks off).

In Vedic market astrology:
  - North latitude → Mandi (bearish)
  - South latitude → Teji  (bullish)

Moon crosses ~2 times per month. All grahas exhibit this at their own
frequency. This is considered one of the highest-priority signals.

Note: the Sun's ecliptic latitude is ~0 by definition (the ecliptic is
defined by the Sun's apparent path), and Rahu/Ketu (the lunar nodes) sit
exactly on the ecliptic by construction — so neither has a meaningful
Shar Parivartan cycle under this definition; they'll show a constant ~0
value and no real crossings, which is astronomically correct, not a bug.
"""

import swisseph as swe
import datetime
import pytz
from .config import MUMBAI_LAT, MUMBAI_LON, TIMEZONE
from .swiss_engine import julian_day_ut, format_ist, utc_jd_to_ist

PLANETS = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "mercury": swe.MERCURY,
    "venus": swe.VENUS,
    "mars": swe.MARS,
    "jupiter": swe.JUPITER,
    "saturn": swe.SATURN,
    "rahu": swe.MEAN_NODE,
    "uranus": swe.URANUS,
    "neptune": swe.NEPTUNE,
    "pluto": swe.PLUTO,
}
# Ketu is a shadow planet (Rahu + 180 deg), handled specially below: since it
# has zero ecliptic latitude like Rahu, its declination is simply -1 * Rahu's
# declination, and it crosses the celestial equator at exactly the same
# moments Rahu does (just in the opposite direction).

# Max days to search forward for next declination crossing
_MAX_SEARCH_DAYS = {
    "moon": 16,       # crosses ~every 13-14 days
    "sun": 200,       # crosses ~every 6 months
    "mercury": 60,
    "venus": 120,
    "mars": 365,
    "jupiter": 400,
    "saturn": 400,
    "rahu": 400,
    "uranus": 400,
    "neptune": 400,
    "pluto": 400,
}


def _get_declination(jd: float, planet_id: int) -> tuple:
    """
    Return (ecliptic_latitude_degrees, latitude_speed) for a planet.
    Named _get_declination (and the API fields are still called
    "declination"/"decl_speed") to avoid an API-breaking rename, but the
    value returned is ecliptic latitude — see module docstring for why.
    """
    flags = swe.FLG_SPEED  # no FLG_EQUATORIAL: default output is ecliptic lon/lat
    data = swe.calc_ut(jd, planet_id, flags)
    # data[0] = (lon, lat, dist, lon_speed, lat_speed, dist_speed)
    lat = data[0][1]
    lat_speed = data[0][4]
    return lat, lat_speed


def _find_next_crossing(jd_start: float, planet_id: int, current_decl: float,
                        max_days: int) -> dict | None:
    """
    Step forward in time to find the next moment declination crosses 0°.
    Uses coarse search (step_days) then bisection to refine.
    Returns dict with crossing info or None if not found.
    """
    # Coarse step: Moon needs finer steps
    step = 0.25 if planet_id == swe.MOON else 1.0
    prev_decl = current_decl
    prev_jd = jd_start

    jd = jd_start + step
    limit_jd = jd_start + max_days

    while jd <= limit_jd:
        decl, _ = _get_declination(jd, planet_id)
        # Check if sign changed (crossed 0°)
        if (prev_decl > 0 and decl <= 0) or (prev_decl < 0 and decl >= 0):
            # Bisection to narrow down
            lo, hi = prev_jd, jd
            for _ in range(30):  # ~30 iterations → sub-second accuracy
                mid = (lo + hi) / 2
                mid_decl, _ = _get_declination(mid, planet_id)
                if (prev_decl > 0 and mid_decl > 0) or (prev_decl < 0 and mid_decl < 0):
                    lo = mid
                else:
                    hi = mid
            cross_jd = (lo + hi) / 2
            cross_decl, _ = _get_declination(cross_jd, planet_id)
            # Direction: N→S or S→N
            if prev_decl > 0:
                direction = "North → South"
                trend = "Mandi → Teji"
            else:
                direction = "South → North"
                trend = "Teji → Mandi"
            # cross_jd is true UT (swisseph's native unit) — convert to IST
            # for a human-readable, correctly-zoned display string.
            cross_dt_ist = utc_jd_to_ist(cross_jd)
            days_away = cross_jd - jd_start
            return {
                "cross_jd": cross_jd,
                "cross_date": format_ist(cross_dt_ist),
                "days_away": round(days_away, 2),
                "direction": direction,
                "trend": trend,
            }
        prev_decl = decl
        prev_jd = jd
        jd += step

    return None


def _crossing_is_today(crossing: dict, dt) -> bool:
    if not crossing:
        return False
    cross_date_ist = utc_jd_to_ist(crossing["cross_jd"])
    return cross_date_ist.strftime("%Y-%m-%d") == dt.strftime("%Y-%m-%d")


def calculate_shar_parivartan(dt=None) -> dict:
    """
    For each planet, calculate:
      - Current declination (degrees)
      - Side: North or South
      - Declination speed (deg/day)
      - Market implication: North=Mandi, South=Teji
      - Next crossing date & direction
      - Days until next crossing
      - Whether that next crossing falls on today's calendar date
    """
    if dt is None:
        tz = pytz.timezone(TIMEZONE)
        dt = datetime.datetime.now(tz)

    jd = julian_day_ut(dt)
    results = {}

    for name, pid in PLANETS.items():
        decl, decl_speed = _get_declination(jd, pid)

        side = "North" if decl >= 0 else "South"
        market = "Mandi" if decl >= 0 else "Teji"

        max_days = _MAX_SEARCH_DAYS.get(name, 200)
        crossing = _find_next_crossing(jd, pid, decl, max_days)

        results[name] = {
            "declination": round(decl, 4),
            "side": side,
            "market": market,
            "decl_speed": round(decl_speed, 6),
            "next_crossing": crossing,
            "crossing_today": _crossing_is_today(crossing, dt),
        }

    # Ketu = Rahu + 180 deg in longitude, zero ecliptic latitude like Rahu,
    # so its declination is simply -1 * Rahu's, and it crosses the celestial
    # equator at exactly the same moments Rahu does (opposite direction).
    if "rahu" in results:
        rahu = results["rahu"]
        ketu_crossing = None
        if rahu["next_crossing"]:
            rc = rahu["next_crossing"]
            flipped_direction = "South → North" if rc["direction"] == "North → South" else "North → South"
            flipped_trend = "Teji → Mandi" if rc["trend"] == "Mandi → Teji" else "Mandi → Teji"
            ketu_crossing = {
                "cross_jd": rc["cross_jd"],
                "cross_date": rc["cross_date"],
                "days_away": rc["days_away"],
                "direction": flipped_direction,
                "trend": flipped_trend,
            }
        ketu_decl = -rahu["declination"]
        results["ketu"] = {
            "declination": round(ketu_decl, 4),
            "side": "North" if ketu_decl >= 0 else "South",
            "market": "Mandi" if ketu_decl >= 0 else "Teji",
            "decl_speed": round(-rahu["decl_speed"], 6),
            "next_crossing": ketu_crossing,
            "crossing_today": _crossing_is_today(ketu_crossing, dt),
        }

    return results


def find_crossings_in_window(planet: str, dt=None, days: int = 30) -> list:
    """
    Find ALL declination crossings for `planet` within the next `days` days
    starting from `dt` (defaults to now). Unlike calculate_shar_parivartan
    (which only returns the single next crossing per planet), this walks
    forward crossing-by-crossing to answer "what all happens for this
    planet in the next N days".
    """
    planet = planet.lower()
    if planet not in PLANETS and planet != "ketu":
        raise ValueError(f"Unknown planet: {planet}")

    if dt is None:
        tz = pytz.timezone(TIMEZONE)
        dt = datetime.datetime.now(tz)
    jd_start = julian_day_ut(dt)
    limit_jd = jd_start + days

    if planet == "ketu":
        # Reuse Rahu's crossings (same moments, opposite direction/trend).
        rahu_crossings = find_crossings_in_window("rahu", dt, days)
        flipped = []
        for c in rahu_crossings:
            flipped.append({
                **c,
                "direction": "South → North" if c["direction"] == "North → South" else "North → South",
                "trend": "Teji → Mandi" if c["trend"] == "Mandi → Teji" else "Mandi → Teji",
            })
        return flipped

    pid = PLANETS[planet]
    decl_cursor, _ = _get_declination(jd_start, pid)
    jd_cursor = jd_start

    crossings = []
    max_iterations = 40  # safety cap, far more than any planet needs in 30 days
    for _ in range(max_iterations):
        remaining_days = limit_jd - jd_cursor
        if remaining_days <= 0:
            break
        crossing = _find_next_crossing(jd_cursor, pid, decl_cursor, remaining_days)
        if not crossing or crossing["cross_jd"] > limit_jd:
            break
        crossings.append(crossing)
        jd_cursor = crossing["cross_jd"] + 0.01
        decl_cursor, _ = _get_declination(jd_cursor, pid)

    return crossings
