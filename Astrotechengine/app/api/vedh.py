"""
Vedh (SBC) API router.
"""
from fastapi import APIRouter, Query
from app.core.swiss_engine import get_planetary_positions, resolve_datetime
from app.core.vedh_engine import vedh_score

router = APIRouter(prefix="/vedh", tags=["Vedh / SBC"])


@router.get("/calculate")
def calc_vedh(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    """Calculate Vedh score based on planetary positions for the given date."""
    raw = get_planetary_positions(resolve_datetime(date))
    # Flatten to { planet: { degree, rashi } }
    planets = {}
    for name, data in raw.items():
        planets[name] = {
            "degree": data["D1"]["longitude"],
            "rashi": data["D1"]["rashi"],
        }
    result = vedh_score(planets)
    return result
