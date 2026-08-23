"""
Budh (Mercury) Special API router.
"""
from fastapi import APIRouter, Query
from app.core.swiss_engine import get_planetary_positions, resolve_datetime
from app.core.budh_engine import evaluate_budh

router = APIRouter(prefix="/budh", tags=["Budh Special"])


@router.get("/evaluate")
def calc_budh(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    """Evaluate Mercury special logic for BankNifty for the given date."""
    raw = get_planetary_positions(resolve_datetime(date))
    planets = {}
    for name, data in raw.items():
        planets[name] = {
            "degree": data["D1"]["longitude"],
            "retrograde": data["D1"]["retrograde"],
            "rashi": data["D1"]["rashi"],
        }
    result = evaluate_budh(planets)
    return result
