"""
SBC (Sarvatobhadra Chakra) API router.
"""
from fastapi import APIRouter, Query
from app.core.swiss_engine import get_planetary_positions, resolve_datetime
from app.core.sbc_engine import calculate_sbc

router = APIRouter(prefix="/sbc", tags=["SBC / Sarvatobhadra Chakra"])


@router.get("/calculate")
def calc_sbc(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    """
    Full SBC Vedh analysis from planetary positions for the given date.
    Returns all vedh, vedh hitting Moon, and SBC score.
    """
    # get_planetary_positions already includes Ketu (Rahu + 180 deg), so no
    # need to compute it separately here anymore.
    raw = get_planetary_positions(resolve_datetime(date))
    planets = {}
    for name, data in raw.items():
        planets[name] = {
            "degree": data["D1"]["longitude"],
            "nakshatra": data["D1"]["nakshatra"],
            "retrograde": data["D1"]["retrograde"],
            "rashi": data["D1"]["rashi"],
        }
    result = calculate_sbc(planets)
    return result
