"""
Hora Engine — Classical planetary-hour system.
From "My Notes (2).docx" (line 150):
  Each day is divided into 24 unequal Horas (12 "day" horas from sunrise to
  sunset, 12 "night" horas from sunset to next sunrise), ruled in the fixed
  Chaldean sequence (Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon), with
  the day's own weekday ruler starting the first hora at sunrise.
  To read a given hour: find its ruling planet (the hora-lord), check that
  planet's current nakshatra, then check where THAT nakshatra's lord
  currently sits. If both the hora-lord and the nakshatra-lord are
  "powerful" (exalted/own-sign/friend-sign), the verdict is Teji.
  The notes themselves flag this method as low-accuracy ("Accuracy kam hoti
  hai") -- treat this as informational, not wired into the master score.
"""
import swisseph as swe
import datetime
import pytz
from .config import (
    MUMBAI_LAT, MUMBAI_LON, TIMEZONE, EXALTATION, PLANET_OWN_SIGN, PLANET_FRIEND_SIGN,
)
from .swiss_engine import get_planetary_positions, format_ist
from .nakshatra_engine import get_nakshatra_lord

swe.set_ephe_path("./ephemeris")
swe.set_sid_mode(swe.SIDM_LAHIRI)

# Chaldean order: slowest to fastest classical planet. Both day and night
# horas continue cycling through this same 7-planet sequence uninterrupted.
CHALDEAN_ORDER = ["saturn", "jupiter", "mars", "sun", "venus", "mercury", "moon"]

# Python weekday (0=Monday..6=Sunday) -> that weekday's ruling planet,
# which starts the first (sunrise) hora of that day.
WEEKDAY_LORD = {
    0: "moon", 1: "mars", 2: "mercury", 3: "jupiter",
    4: "venus", 5: "saturn", 6: "sun",
}


def _julian_ut(dt: datetime.datetime) -> float:
    utc = dt.astimezone(pytz.utc)
    return swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600)


def _sun_event(dt: datetime.datetime, event: int, lat=MUMBAI_LAT, lon=MUMBAI_LON) -> datetime.datetime:
    """event: swe.CALC_RISE or swe.CALC_SET. Returns a UTC-aware datetime."""
    jd = _julian_ut(dt)
    res, tret = swe.rise_trans(jd, swe.SUN, event, (lon, lat, 0))
    if res != 0:
        raise ValueError("Sun rise/set event not found (circumpolar?) for this date/location")
    y, m, d, h = swe.revjul(tret[0])
    hour = int(h)
    minute = int((h - hour) * 60)
    second = int((((h - hour) * 60) - minute) * 60)
    return datetime.datetime(y, m, d, hour, minute, second, tzinfo=pytz.utc)


def _is_powerful(planet: str, rashi) -> bool:
    """Exalted, own-sign, or friend-sign -- same definition of "powerful"
    scoring_engine.py's Rule 5 already uses."""
    if planet is None or rashi is None:
        return False
    exalt = EXALTATION.get(planet)
    if isinstance(exalt, (list, tuple)):
        if rashi in exalt:
            return True
    elif exalt == rashi:
        return True
    if rashi in PLANET_OWN_SIGN.get(planet, []):
        return True
    if rashi in PLANET_FRIEND_SIGN.get(planet, []):
        return True
    return False


def calculate_hora(dt: datetime.datetime = None) -> dict:
    """
    Determine the current Hora (planetary hour) for the given datetime
    (Mumbai), and check whether both the hora-lord and its nakshatra-lord
    are powerful.
    """
    tz = pytz.timezone(TIMEZONE)
    if dt is None:
        dt = datetime.datetime.now(tz)
    elif dt.tzinfo is None:
        dt = tz.localize(dt)

    today_midnight = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    sunrise_today = _sun_event(today_midnight, swe.CALC_RISE).astimezone(tz)
    sunset_today = _sun_event(today_midnight, swe.CALC_SET).astimezone(tz)

    if dt < sunrise_today:
        # Still in the previous night's horas (between yesterday's sunset
        # and today's sunrise) -- the hora-day belongs to yesterday.
        yesterday = today_midnight - datetime.timedelta(days=1)
        sunset_prev = _sun_event(yesterday, swe.CALC_SET).astimezone(tz)
        day_start, day_end, is_day = sunset_prev, sunrise_today, False
        weekday_ref = (dt.weekday() - 1) % 7
    elif dt < sunset_today:
        day_start, day_end, is_day = sunrise_today, sunset_today, True
        weekday_ref = dt.weekday()
    else:
        sunrise_next = _sun_event(today_midnight + datetime.timedelta(days=1), swe.CALC_RISE).astimezone(tz)
        day_start, day_end, is_day = sunset_today, sunrise_next, False
        weekday_ref = dt.weekday()

    span_seconds = (day_end - day_start).total_seconds()
    hora_length = span_seconds / 12.0
    elapsed = (dt - day_start).total_seconds()
    hora_index = min(11, max(0, int(elapsed // hora_length)))

    start_lord = WEEKDAY_LORD[weekday_ref]
    start_idx = CHALDEAN_ORDER.index(start_lord)
    offset = hora_index if is_day else (12 + hora_index)
    hora_lord = CHALDEAN_ORDER[(start_idx + offset) % 7]

    hora_start = day_start + datetime.timedelta(seconds=hora_index * hora_length)
    hora_end = hora_start + datetime.timedelta(seconds=hora_length)

    positions = get_planetary_positions(dt)
    hora_lord_pos = positions.get(hora_lord)
    hora_lord_nak = hora_lord_pos["D1"]["nakshatra"] if hora_lord_pos else None
    nak_lord = get_nakshatra_lord(hora_lord_nak).lower() if hora_lord_nak else None
    nak_lord_pos = positions.get(nak_lord) if nak_lord else None

    hora_lord_powerful = _is_powerful(hora_lord, hora_lord_pos["D1"]["rashi"]) if hora_lord_pos else False
    nak_lord_powerful = _is_powerful(nak_lord, nak_lord_pos["D1"]["rashi"]) if nak_lord_pos else False

    verdict = "Teji" if (hora_lord_powerful and nak_lord_powerful) else "Neutral"

    return {
        "checked_at": format_ist(dt),
        "is_day": is_day,
        "hora_number": hora_index + 1,
        "hora_start": format_ist(hora_start),
        "hora_end": format_ist(hora_end),
        "hora_lord": hora_lord,
        "hora_lord_powerful": hora_lord_powerful,
        "hora_lord_nakshatra": hora_lord_nak,
        "nakshatra_lord": nak_lord,
        "nakshatra_lord_powerful": nak_lord_powerful,
        "verdict": verdict,
        "note": "Low accuracy per the source notes — informational only, not wired into the master score.",
    }
