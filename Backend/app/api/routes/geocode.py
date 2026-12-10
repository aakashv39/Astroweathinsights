"""Birth-place search for the report forms (OpenStreetMap Nominatim, proxied).

Proxied so the browser doesn't call a third party directly and so results can
be cached. Nominatim's usage policy: max 1 request/second, identify the client.
"""

import asyncio
import time

import httpx
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(tags=["Geocode"])

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_HEADERS = {"User-Agent": "AstroTechWealth-Website/1.0"}
_cache: dict[str, list] = {}
_lock = asyncio.Lock()
_last_call = 0.0


@router.get("/geocode")
async def geocode(q: str = Query(..., min_length=2, max_length=120)):
    global _last_call
    key = q.strip().lower()
    if key in _cache:
        return _cache[key]

    async with _lock:  # respect 1 request/second
        wait = 1.0 - (time.monotonic() - _last_call)
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            async with httpx.AsyncClient(timeout=10, headers=_HEADERS) as client:
                resp = await client.get(NOMINATIM_URL, params={
                    "q": q, "format": "jsonv2", "limit": 6, "addressdetails": 0,
                })
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            raise HTTPException(status_code=502, detail="Place search is unavailable. Enter latitude/longitude manually.")
        finally:
            _last_call = time.monotonic()

    results = [
        {"name": item.get("display_name"), "lat": round(float(item["lat"]), 4), "lon": round(float(item["lon"]), 4)}
        for item in data if "lat" in item and "lon" in item
    ]
    if len(_cache) > 2000:
        _cache.clear()
    _cache[key] = results
    return results
