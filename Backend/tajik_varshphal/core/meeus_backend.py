"""
Pure-Python ephemeris backend with the subset of the pyswisseph API that
`ephemeris.py` uses — built on PyMeeus (VSOP87 planets, ELP-2000/82 Moon,
IAU 1980 nutation; Jean Meeus, *Astronomical Algorithms*, 2nd ed.).

Why it exists: pyswisseph is a compiled extension. Where it can't be loaded
(not installed, or blocked — e.g. Windows Smart App Control refuses unsigned
DLLs), `ephemeris.py` falls back to this module instead. pyswisseph is
always preferred when it imports.

Accuracy vs. Swiss Ephemeris: planets and Sun within ~1 arcminute, Moon within
~10 arcseconds, ascendant within a few arcseconds of the same formula. Two
documented simplifications, both under 1':
  • positions are always *apparent* (light-time + aberration + nutation);
    FLG_TRUEPOS (geometric) is accepted but not applied.
  • `houses()` computes the true ascendant and MC; the 12 cusps it returns
    are equal-house from the ascendant (callers here only use ascmc[0]).
"""

from math import atan2, cos, degrees, radians, sin, tan

from pymeeus.Angle import Angle
from pymeeus.Coordinates import (
    equatorial2ecliptical,
    mean_obliquity,
    nutation_longitude,
    nutation_obliquity,
    true_obliquity,
)
from pymeeus.Epoch import Epoch
from pymeeus.Jupiter import Jupiter
from pymeeus.Mars import Mars
from pymeeus.Mercury import Mercury
from pymeeus.Moon import Moon
from pymeeus.Saturn import Saturn
from pymeeus.Sun import Sun
from pymeeus.Venus import Venus

# --- Constants: same values as pyswisseph ----------------------------------
SUN, MOON, MERCURY, VENUS, MARS, JUPITER, SATURN = 0, 1, 2, 3, 4, 5, 6
MEAN_NODE, TRUE_NODE = 10, 11
ECL_NUT = -1

FLG_SWIEPH = 2
FLG_TRUEPOS = 16
FLG_SPEED = 256

SIDM_LAHIRI = 1

BACKEND_NAME = "pymeeus (pure-Python fallback)"

_PLANETS = {MERCURY: Mercury, VENUS: Venus, MARS: Mars, JUPITER: Jupiter, SATURN: Saturn}

# Half-width (days) of the central difference used for speeds.
_SPEED_STEP = 1.0 / 24.0


# --- Time ---------------------------------------------------------------------
def julday(year: int, month: int, day: int, hour: float = 0.0) -> float:
    """Julian Day (UT) for a Gregorian calendar date — Meeus ch. 7."""
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + a // 4
    return (int(365.25 * (year + 4716)) + int(30.6001 * (month + 1))
            + day + hour / 24.0 + b - 1524.5)


def _tt_epoch(jd_ut: float) -> Epoch:
    """Planetary theories run on Terrestrial Time: JDE = JD(UT) + ΔT."""
    y, m, _ = Epoch(jd_ut).get_date()
    delta_t_seconds = Epoch.tt2ut(y, m)
    return Epoch(jd_ut + delta_t_seconds / 86400.0)


# --- Positions ----------------------------------------------------------------
def _ecliptic_of_date(jd_ut: float, body: int):
    """Apparent geocentric (longitude, latitude, distance) in degrees / AU."""
    e = _tt_epoch(jd_ut)

    if body == SUN:
        lon, lat, r = Sun.apparent_geocentric_position(e, nutation=True)
        return lon(), lat(), r

    if body == MOON:
        lon, lat, dist_km, _ = Moon.apparent_ecliptical_pos(e)
        return lon(), lat(), dist_km / 149597870.7

    if body in (MEAN_NODE, TRUE_NODE):
        node = (Moon.longitude_mean_ascending_node(e) if body == MEAN_NODE
                else Moon.longitude_true_ascending_node(e))
        # Swiss Ephemeris reports nodes in the ecliptic of date (with nutation)
        return (node() + nutation_longitude(e)()) % 360.0, 0.0, 0.0

    planet = _PLANETS.get(body)
    if planet is None:
        raise ValueError(f"meeus_backend: unsupported body {body}")
    ra, dec, _ = planet.geocentric_position(e)
    lon, lat = equatorial2ecliptical(ra, dec, true_obliquity(e))
    return lon(), lat(), 0.0


def _wrap180(x: float) -> float:
    return (x + 180.0) % 360.0 - 180.0


def calc_ut(jd_ut: float, body: int, flags: int = FLG_SWIEPH | FLG_SPEED):
    """
    Mirrors swisseph.calc_ut:
      planets  -> ((lon, lat, dist, lon_speed, lat_speed, dist_speed), flags)
      ECL_NUT  -> ((true_obliquity, mean_obliquity, dpsi, deps, 0, 0), flags)
    Speeds (deg/day) are filled only when FLG_SPEED is set, as in Swiss Ephemeris.
    """
    if body == ECL_NUT:
        e = _tt_epoch(jd_ut)
        return ((true_obliquity(e)(), mean_obliquity(e)(),
                 nutation_longitude(e)(), nutation_obliquity(e)(), 0.0, 0.0), flags)

    lon, lat, dist = _ecliptic_of_date(jd_ut, body)
    lon_speed = lat_speed = 0.0
    if flags & FLG_SPEED:
        lon_a, lat_a, _ = _ecliptic_of_date(jd_ut - _SPEED_STEP, body)
        lon_b, lat_b, _ = _ecliptic_of_date(jd_ut + _SPEED_STEP, body)
        lon_speed = _wrap180(lon_b - lon_a) / (2 * _SPEED_STEP)
        lat_speed = (lat_b - lat_a) / (2 * _SPEED_STEP)
    return ((lon % 360.0, lat, dist, lon_speed, lat_speed, 0.0), flags)


# --- Houses -------------------------------------------------------------------
def _apparent_sidereal_time_deg(jd_ut: float) -> float:
    """Greenwich apparent sidereal time in degrees — Meeus eq. 12.4 + nutation."""
    t = (jd_ut - 2451545.0) / 36525.0
    gmst = (280.46061837 + 360.98564736629 * (jd_ut - 2451545.0)
            + 0.000387933 * t * t - t ** 3 / 38710000.0)
    e = _tt_epoch(jd_ut)
    eq_equinoxes = nutation_longitude(e)() * cos(radians(true_obliquity(e)()))
    return (gmst + eq_equinoxes) % 360.0


def houses(jd_ut: float, lat: float, lon: float, hsys=b"P"):
    """
    Mirrors swisseph.houses -> (cusps[12], ascmc[8]).
    ascmc[0] = ascendant, ascmc[1] = MC, ascmc[2] = ARMC (all tropical, degrees).
    Cusps are equal-house from the ascendant (see module docstring).
    """
    armc = (_apparent_sidereal_time_deg(jd_ut) + lon) % 360.0
    eps = radians(true_obliquity(_tt_epoch(jd_ut))())
    th, phi = radians(armc), radians(lat)

    asc = degrees(atan2(cos(th), -(sin(th) * cos(eps) + tan(phi) * sin(eps)))) % 360.0
    mc = degrees(atan2(sin(th), cos(th) * cos(eps))) % 360.0

    cusps = tuple((asc + 30.0 * i) % 360.0 for i in range(12))
    ascmc = (asc, mc, armc, 0.0, 0.0, 0.0, 0.0, 0.0)
    return cusps, ascmc


def set_sid_mode(*_args, **_kwargs):
    """No-op: ephemeris.py applies the Lahiri ayanamsa itself."""


def set_ephe_path(*_args, **_kwargs):
    """No-op: no data files needed."""
