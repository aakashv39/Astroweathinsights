"""
Debug/testing API router — JSON equivalents of the Gradio demo panel's buttons
(gradio_app.py). Exposes engines the public API doesn't otherwise cover
(reversal, KP intraday, advanced aspects, shar parivartan) plus "all planets"
convenience views of engines whose public routes only take single-value params.
"""
import datetime as _dt
from fastapi import APIRouter, Query, HTTPException
from app.core.swiss_engine import get_planetary_positions, resolve_datetime
from app.core.nakshatra_engine import get_nakshatra_name, get_nakshatra_lord, get_nakshatra_pada
from app.core.tithi_engine import calculate_tithi, is_purnima, is_amavasya
from app.core.rashi_engine import get_rashi_type, rashi_score, is_jaltarva, is_agni
from app.core.combust_engine import is_combust, combust_score
from app.core.aspect_engine import calculate_aspect
from app.core.navansh_engine import navansh_score
from app.core.reversal_engine import should_reverse
from app.core.shar_parivartan_engine import calculate_shar_parivartan, find_crossings_in_window, find_all_crossings
from app.core.kp_engine import calculate_kp_intraday
from app.core.aspect_advanced_engine import calculate_daily_aspects
from app.core.hora_engine import calculate_hora
from app.core.sector_engine import evaluate_sectors
from app.core.yearly_engine import evaluate_yearly_view

router = APIRouter(prefix="/debug", tags=["Debug"])

DATE_Q = Query(None, description="YYYY-MM-DD, defaults to today")


def _get_raw(date=None):
    return get_planetary_positions(resolve_datetime(date))


@router.get("/nakshatra")
def debug_nakshatra(date: str = DATE_Q):
    raw = _get_raw(date)
    result = {}
    for name, data in raw.items():
        nak = data["D1"]["nakshatra"]
        lon = data["D1"]["longitude"]
        result[name] = {
            "nakshatra": nak,
            "name": get_nakshatra_name(nak),
            "pada": get_nakshatra_pada(lon),
            "lord": get_nakshatra_lord(nak),
        }
    return result


@router.get("/tithi")
def debug_tithi(date: str = DATE_Q):
    raw = _get_raw(date)
    sun_deg = raw["sun"]["D1"]["longitude"]
    moon_deg = raw["moon"]["D1"]["longitude"]
    tithi = calculate_tithi(sun_deg, moon_deg)
    return {
        "sun_longitude": sun_deg,
        "moon_longitude": moon_deg,
        "tithi": tithi,
        "purnima": is_purnima(tithi),
        "amavasya": is_amavasya(tithi),
    }


@router.get("/rashi")
def debug_rashi(date: str = DATE_Q):
    raw = _get_raw(date)
    result = {}
    for name, data in raw.items():
        r = data["D1"]["rashi"]
        result[name] = {
            "rashi": r,
            "type": get_rashi_type(r),
            "score": rashi_score(r),
            "is_jaltarva": is_jaltarva(r),
            "is_agni": is_agni(r),
        }
    return result


@router.get("/combust")
def debug_combust(date: str = DATE_Q):
    raw = _get_raw(date)
    sun_deg = raw["sun"]["D1"]["longitude"]
    result = {}
    for name, data in raw.items():
        if name == "sun":
            continue
        deg = data["D1"]["longitude"]
        diff = abs(deg - sun_deg)
        diff = min(diff, 360 - diff)
        result[name] = {
            "combust": is_combust(name, deg, sun_deg),
            "score": combust_score(name, deg, sun_deg),
            "distance_from_sun": diff,
        }
    return result


@router.get("/aspects")
def debug_aspects(date: str = DATE_Q):
    raw = _get_raw(date)
    planets_list = list(raw.keys())
    aspects = []
    for i in range(len(planets_list)):
        for j in range(i + 1, len(planets_list)):
            p1, p2 = planets_list[i], planets_list[j]
            d1 = raw[p1]["D1"]["longitude"]
            d2 = raw[p2]["D1"]["longitude"]
            asp = calculate_aspect(d1, d2)
            if asp["score"] != 0:
                aspects.append({"planet1": p1, "planet2": p2, **asp})
    return {"aspects": aspects}


@router.get("/navansh")
def debug_navansh(date: str = DATE_Q):
    raw = _get_raw(date)
    result = {}
    for name, data in raw.items():
        d1_rashi = data["D1"]["rashi"]
        d9_rashi = data["D9"]["navansh_rashi"]
        result[name] = {
            "d1_rashi": d1_rashi,
            "d9_rashi": d9_rashi,
            "barguttam": d1_rashi == d9_rashi,
            "score": navansh_score(d1_rashi, d9_rashi),
        }
    return result


@router.get("/reversal")
def debug_reversal(date: str = DATE_Q):
    raw = _get_raw(date)
    sun_deg = raw["sun"]["D1"]["longitude"]
    result = {}
    for name, data in raw.items():
        if name == "sun":
            continue
        pdata = {
            "degree": data["D1"]["longitude"],
            "retrograde": data["D1"]["retrograde"],
            "rashi": data["D1"]["rashi"],
        }
        result[name] = {
            "reverse": should_reverse(name, pdata, sun_deg),
            "retrograde": data["D1"]["retrograde"],
            "rashi": data["D1"]["rashi"],
        }
    return result


@router.get("/shar-parivartan")
def debug_shar_parivartan(date: str = DATE_Q):
    return calculate_shar_parivartan(resolve_datetime(date))


@router.get("/shar-parivartan/upcoming")
def debug_shar_parivartan_upcoming(
    planet: str = Query(..., description="e.g. moon, sun, rahu, ketu, uranus..."),
    days: int = Query(30, ge=1, le=365, description="How many days ahead to search"),
    date: str = DATE_Q,
):
    """All declination (Shar Parivartan) crossings for one planet within the
    next `days` days — not just the single next one."""
    try:
        crossings = find_crossings_in_window(planet.lower(), resolve_datetime(date), days)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"planet": planet.lower(), "days": days, "crossings": crossings}


@router.get("/shar-parivartan/all-crossings")
def debug_shar_parivartan_all_crossings(
    days: int = Query(45, ge=1, le=365, description="How many days ahead to search"),
    date: str = DATE_Q,
):
    """All declination (Shar Parivartan) crossings for every tracked planet
    within the next `days` days, merged into one chronological list — so a
    fast mover like the Moon shows all of its crossings in the window, not
    just the single nearest one."""
    return {"days": days, "crossings": find_all_crossings(resolve_datetime(date), days)}


@router.get("/kp-intraday")
def debug_kp_intraday(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    if date:
        try:
            d = _dt.datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            d = _dt.datetime.now()
    else:
        d = _dt.datetime.now()
    return {"date": d.strftime("%Y-%m-%d"), "slots": calculate_kp_intraday(date=d)}


@router.get("/aspects-advanced")
def debug_aspects_advanced(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    if date:
        try:
            d = _dt.datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            d = _dt.datetime.now()
    else:
        d = _dt.datetime.now()
    aspects = calculate_daily_aspects(date=d)
    return {"date": d.strftime("%Y-%m-%d"), "aspects": aspects}


@router.get("/hora")
def debug_hora(date: str = DATE_Q):
    return calculate_hora(resolve_datetime(date))


@router.get("/sector")
def debug_sector(date: str = DATE_Q):
    raw = _get_raw(date)
    planets = {
        name: {
            "degree": data["D1"]["longitude"],
            "rashi": data["D1"]["rashi"],
            "nakshatra": data["D1"]["nakshatra"],
        }
        for name, data in raw.items()
    }
    return evaluate_sectors(planets)


@router.get("/yearly-view")
def debug_yearly_view(date: str = DATE_Q):
    raw = _get_raw(date)
    planets = {
        name: {
            "degree": data["D1"]["longitude"],
            "rashi": data["D1"]["rashi"],
        }
        for name, data in raw.items()
    }
    return evaluate_yearly_view(planets)
