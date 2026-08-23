"""
Yog (Pap Khatri) API router.
"""
from fastapi import APIRouter, Query
from app.core.swiss_engine import get_planetary_positions, resolve_datetime
from app.core.yog_engine import pap_khatri_yog

router = APIRouter(prefix="/yog", tags=["Yog"])


@router.get("/pap-khatri")
def calc_pap_khatri(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    """Check Pap Khatri Yog from planetary positions for the given date."""
    raw = get_planetary_positions(resolve_datetime(date))
    planets = {}
    for name, data in raw.items():
        planets[name] = {"degree": data["D1"]["longitude"]}
    result = pap_khatri_yog(planets)
    return result
