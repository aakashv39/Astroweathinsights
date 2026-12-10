import httpx
from fastapi import APIRouter, Depends, HTTPException

from app import schemas
from app.core import security
from app.core.config import ASTROTECHENGINE_URL

router = APIRouter(tags=["Trading Insights"])


@router.get("/trading-insights/daily")
async def trading_insights_daily(current_user: schemas.User = Depends(security.get_current_user)):
    """Proxies Astrotechengine's /predict/daily (see ASTROTECHENGINE_URL)."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{ASTROTECHENGINE_URL}/predict/daily")
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Trading insights engine unavailable: {str(e)}")
