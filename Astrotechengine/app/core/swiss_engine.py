import swisseph as swe
import datetime
import pytz
from .config import MUMBAI_LAT, MUMBAI_LON, TIMEZONE
from .nakshatra_engine import calculate_nakshatra
from .tithi_engine import calculate_tithi

# Set ephemeris path (ensure you have the Swiss Ephemeris files in ./ephemeris)
swe.set_ephe_path("./ephemeris")

# Use Lahiri Ayanamsha for sidereal (Vedic) calculations
swe.set_sid_mode(swe.SIDM_LAHIRI)

RASHI_NAMES = {
    1: "Aries", 2: "Taurus", 3: "Gemini", 4: "Cancer",
    5: "Leo", 6: "Virgo", 7: "Libra", 8: "Scorpio",
    9: "Sagittarius", 10: "Capricorn", 11: "Aquarius", 12: "Pisces",
}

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
# Ketu is a shadow planet, not a real ephemeris body — always exactly 180 deg
# from Rahu. Computed separately below, after Rahu, matching the convention
# already used in aspect_advanced_engine.py.

def get_mumbai_datetime():
    tz = pytz.timezone(TIMEZONE)
    return datetime.datetime.now(tz)

def resolve_datetime(date_str=None):
    """
    Resolve an optional 'YYYY-MM-DD' date string into a datetime for engines
    to compute against. Combines the given date with the CURRENT time-of-day
    (Mumbai local) so callers get a sensible snapshot for that day rather than
    always defaulting to midnight. Falls back to right now if date_str is
    None or unparseable.
    """
    now = get_mumbai_datetime()
    if not date_str:
        return now
    try:
        d = datetime.datetime.strptime(date_str, "%Y-%m-%d")
        return now.replace(year=d.year, month=d.month, day=d.day)
    except ValueError:
        return now

def julian_day_ut(dt) -> float:
    """
    Convert a datetime to a Julian Day in TRUE Universal Time — swe.julday()
    and every swisseph position call expects UT, but this codebase's `dt`
    objects are IST wall-clock time. Previously several engines fed IST
    hour/minute straight into swe.julday() as if it were already UT, which
    silently computed positions for a moment ~5.5 hours in the future
    (verified: Moon's longitude was off by ~2.7 deg "right now"). Always
    convert to true UTC first.
    """
    if dt.tzinfo is None:
        dt = pytz.timezone(TIMEZONE).localize(dt)
    utc = dt.astimezone(pytz.utc)
    return swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600)


def format_ist(dt) -> str:
    """Human-readable IST timestamp, e.g. '13 Aug 2026, 03:26 PM IST'."""
    if dt.tzinfo is None:
        dt = pytz.timezone(TIMEZONE).localize(dt)
    dt_ist = dt.astimezone(pytz.timezone(TIMEZONE))
    return dt_ist.strftime("%d %b %Y, %I:%M %p IST")


def utc_jd_to_ist(jd: float) -> datetime.datetime:
    """Convert a Julian Day (true UT, e.g. from a swisseph search/bisection
    result) back into an IST-aware datetime."""
    y, m, d, h = swe.revjul(jd)
    hours = int(h)
    minutes = int((h - hours) * 60)
    seconds = int(round((((h - hours) * 60) - minutes) * 60))
    dt_utc = datetime.datetime(y, m, d, hours, minutes, seconds, tzinfo=pytz.utc)
    return dt_utc.astimezone(pytz.timezone(TIMEZONE))


def calculate_navansh(longitude):
    """
    Proper Vedic D9 Navansh calculation.
    Navansh starting rashi depends on D1 rashi element:
      Fire  (1,5,9)  → starts from Aries (1)
      Earth (2,6,10) → starts from Capricorn (10)
      Air   (3,7,11) → starts from Libra (7)
      Water (4,8,12) → starts from Cancer (4)
    """
    d1_rashi = int(longitude // 30) + 1
    pada_index = int((longitude % 30) / (30 / 9))  # 0–8
    navansh_rashi = (((d1_rashi - 1) * 9 + pada_index) % 12) + 1
    return navansh_rashi

def get_planetary_positions(dt=None):
    if dt is None:
        dt = get_mumbai_datetime()
    jd = julian_day_ut(dt)
    positions = {}
    sun_long = None
    moon_long = None
    # Sidereal flag for Lahiri ayanamsha
    flags = swe.FLG_SIDEREAL | swe.FLG_SPEED
    # First pass: get Sun and Moon longitude for Tithi (use tropical for tithi)
    for name, pid in PLANETS.items():
        data = swe.calc_ut(jd, pid, flags)
        longitude = data[0][0]
        if longitude < 0:
            longitude += 360
        if name == "sun":
            sun_long = longitude
        if name == "moon":
            moon_long = longitude
    # Second pass: build positions with nakshatra and tithi
    for name, pid in PLANETS.items():
        data = swe.calc_ut(jd, pid, flags)
        longitude = data[0][0]
        if longitude < 0:
            longitude += 360
        speed = data[0][3]
        rashi = int(longitude // 30) + 1
        degree_in_rashi = longitude % 30
        retrograde = speed < 0
        navansh_rashi = calculate_navansh(longitude)
        nakshatra = calculate_nakshatra(longitude)
        tithi = None
        if sun_long is not None and moon_long is not None and name in ("sun", "moon"):
            tithi = calculate_tithi(sun_long, moon_long)
        # Format degree as DD:MM:SS
        deg_int = int(degree_in_rashi)
        min_part = (degree_in_rashi - deg_int) * 60
        min_int = int(min_part)
        sec_int = int((min_part - min_int) * 60)
        deg_dms = f"{deg_int:02d}:{min_int:02d}:{sec_int:02d}"
        positions[name] = {
            "D1": {
                "longitude": round(longitude, 4),
                "rashi": rashi,
                "rashi_name": RASHI_NAMES.get(rashi, ""),
                "degree_in_rashi": round(degree_in_rashi, 4),
                "degree_dms": deg_dms,
                "retrograde": retrograde,
                "speed": round(speed, 6),
                "nakshatra": nakshatra,
                "tithi": tithi if tithi is not None else "-"
            },
            "D9": {
                "navansh_rashi": navansh_rashi,
                "navansh_rashi_name": RASHI_NAMES.get(navansh_rashi, "")
            }
        }

    # Ketu = Rahu + 180 deg (shadow planet, not a real ephemeris body).
    # retrograde is fixed False here to match the convention already used in
    # aspect_advanced_engine.py's Ketu computation.
    if "rahu" in positions:
        ketu_lon = (positions["rahu"]["D1"]["longitude"] + 180) % 360
        ketu_rashi = int(ketu_lon // 30) + 1
        ketu_degree_in_rashi = ketu_lon % 30
        ketu_navansh_rashi = calculate_navansh(ketu_lon)
        deg_int = int(ketu_degree_in_rashi)
        min_part = (ketu_degree_in_rashi - deg_int) * 60
        min_int = int(min_part)
        sec_int = int((min_part - min_int) * 60)
        ketu_deg_dms = f"{deg_int:02d}:{min_int:02d}:{sec_int:02d}"
        positions["ketu"] = {
            "D1": {
                "longitude": round(ketu_lon, 4),
                "rashi": ketu_rashi,
                "rashi_name": RASHI_NAMES.get(ketu_rashi, ""),
                "degree_in_rashi": round(ketu_degree_in_rashi, 4),
                "degree_dms": ketu_deg_dms,
                "retrograde": False,
                "speed": positions["rahu"]["D1"]["speed"],
                "nakshatra": calculate_nakshatra(ketu_lon),
                "tithi": "-"
            },
            "D9": {
                "navansh_rashi": ketu_navansh_rashi,
                "navansh_rashi_name": RASHI_NAMES.get(ketu_navansh_rashi, "")
            }
        }

    return positions
