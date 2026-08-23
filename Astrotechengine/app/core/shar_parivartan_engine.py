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

Sun and Rahu/Ketu are deliberately excluded (not just filtered at display
time): the Sun's ecliptic latitude is ~0 by definition (the ecliptic IS the
Sun's apparent path — verified empirically, max |latitude| over a year is
~0.0002 deg, pure numerical noise), and Rahu/Ketu (the lunar nodes) sit
EXACTLY on the ecliptic by construction (verified: latitude is exactly 0 at
every sample point). None of the three ever has a real node crossing, so
computing "crossings" for them was only ever detecting noise-level sign
flips, not a real Shar Parivartan event.
"""

import swisseph as swe
import datetime
import pytz
from .config import MUMBAI_LAT, MUMBAI_LON, TIMEZONE
from .swiss_engine import julian_day_ut, format_ist, utc_jd_to_ist

PLANETS = {
    "moon": swe.MOON,
    "mercury": swe.MERCURY,
    "venus": swe.VENUS,
    "mars": swe.MARS,
    "jupiter": swe.JUPITER,
    "saturn": swe.SATURN,
    "uranus": swe.URANUS,
    "neptune": swe.NEPTUNE,
    "pluto": swe.PLUTO,
}
# Sun and Rahu/Ketu are intentionally not here — see module docstring.

# Max days to search forward for next declination crossing
_MAX_SEARCH_DAYS = {
    "moon": 16,       # crosses ~every 13-14 days
    "mercury": 60,
    "venus": 120,
    "mars": 365,
    "jupiter": 400,
    "saturn": 400,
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
    if planet not in PLANETS:
        raise ValueError(f"Unknown planet: {planet}")

    if dt is None:
        tz = pytz.timezone(TIMEZONE)
        dt = datetime.datetime.now(tz)
    jd_start = julian_day_ut(dt)
    limit_jd = jd_start + days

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
        # _find_next_crossing computes days_away relative to jd_cursor (the
        # search cursor, which advances past each crossing found so far), not
        # the window's true start — override it here so days_away/sorting
        # stays correct for the 2nd+ crossing in a multi-crossing scan.
        crossing["days_away"] = round(crossing["cross_jd"] - jd_start, 2)
        crossings.append(crossing)
        jd_cursor = crossing["cross_jd"] + 0.01
        decl_cursor, _ = _get_declination(jd_cursor, pid)

    return crossings


def find_all_crossings(dt=None, days: int = 45) -> list:
    """
    Find every declination crossing for every tracked planet within the next
    `days` days, merged into one chronological list. calculate_shar_parivartan
    only returns each planet's single nearest crossing, which hides faster
    movers' later events in the same window — e.g. the Moon crosses ~twice a
    month, so a "next crossing only" view can miss its second crossing even
    though it still falls within the displayed month.
    """
    if dt is None:
        tz = pytz.timezone(TIMEZONE)
        dt = datetime.datetime.now(tz)

    all_crossings = []
    for planet in PLANETS:
        for crossing in find_crossings_in_window(planet, dt, days):
            all_crossings.append({
                "planet": planet,
                "cross_date": crossing["cross_date"],
                "direction": crossing["direction"],
                "trend": crossing["trend"],
                "days_away": crossing["days_away"],
                "today": _crossing_is_today(crossing, dt),
            })

    all_crossings.sort(key=lambda c: c["days_away"])
    return all_crossings
