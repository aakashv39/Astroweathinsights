from fastapi import APIRouter, Query
from app.core.swiss_engine import get_planetary_positions, resolve_datetime

router = APIRouter()

@router.get("/astro/d1d9")
def get_d1_d9(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    """
    Returns D1 (Rashi) and D9 (Navansh) planetary positions for Mumbai,
    for the given date (or right now if omitted).
    """
    positions = get_planetary_positions(resolve_datetime(date))
    return positions
