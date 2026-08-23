from fastapi import APIRouter, Query
from app.core.rashi_parivartan_engine import calculate_rashi_parivartan
from app.core.swiss_engine import resolve_datetime

router = APIRouter(prefix="/rashi-parivartan", tags=["Rashi Parivartan"])


@router.get("/calculate")
def get_rashi_parivartan(date: str = Query(None, description="YYYY-MM-DD, defaults to today")):
    """Get Rashi Parivartan (sign change) data for all planets, for the given date."""
    return calculate_rashi_parivartan(resolve_datetime(date))
