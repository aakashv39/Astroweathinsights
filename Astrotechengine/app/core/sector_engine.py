"""
Sector Analysis Engine.
From "My Notes (2).docx" (lines 152-153, 157):
  Check which nakshatra and rashi Mars/Mercury/Venus/Sun are in. Whichever
  planet is in its own rashi or own nakshatra -> that planet's sector is
  bullish/increasing. Bigger (slower) planets show results ~15 minutes
  before the actual move.

IMPORTANT — placeholder data: the notes reference a separate "sector wise
sheet" (planet/nakshatra -> market-sector mapping) that isn't included in
the source document, so the actual sector names below are a reasonable,
commonly-used default (not verified against your real sheet). The strength
detection itself (own-sign / own-nakshatra) is fully computed from real
planetary positions; only the SECTOR LABELS are placeholders. Replace
PLANET_SECTORS with your real mapping once available.
"""
from .config import PLANET_OWN_SIGN
from .nakshatra_engine import get_nakshatra_lord

SECTOR_PLANETS = ["sun", "mercury", "venus", "mars"]

# Placeholder — replace with the real "sector wise sheet" mapping.
PLANET_SECTORS = {
    "sun": "Government / Energy / Gold",
    "mercury": "IT / Telecom / Media",
    "venus": "Auto / Luxury / Entertainment",
    "mars": "Defence / Metals / Real Estate",
    "moon": "Pharma / FMCG / Liquids",
    "jupiter": "Banking / Finance / Education",
    "saturn": "Infrastructure / Mining / Labor-intensive",
    "rahu": "Technology / Foreign-linked",
    "ketu": "Research / Spiritual / Niche",
}

# Bigger/slower planets show sector results ~15 min before the actual move.
EARLY_SIGNAL_PLANETS = {"jupiter", "saturn", "uranus", "neptune", "pluto"}


def evaluate_sectors(planets: dict) -> dict:
    """
    planets: dict of planet name -> {degree, rashi, nakshatra}.
    Returns per-planet own-sign/own-nakshatra strength and its (placeholder)
    sector label.
    """
    results = []
    for p in SECTOR_PLANETS:
        if p not in planets:
            continue
        data = planets[p]
        rashi = data.get("rashi")
        nakshatra = data.get("nakshatra")
        in_own_sign = rashi in PLANET_OWN_SIGN.get(p, [])
        nak_lord = get_nakshatra_lord(nakshatra).lower() if nakshatra else None
        in_own_nakshatra = nak_lord == p
        strong = in_own_sign or in_own_nakshatra
        results.append({
            "planet": p,
            "sector": PLANET_SECTORS.get(p, "Unknown"),
            "rashi": rashi,
            "nakshatra": nakshatra,
            "nakshatra_lord": nak_lord,
            "in_own_sign": in_own_sign,
            "in_own_nakshatra": in_own_nakshatra,
            "strong": strong,
            "early_signal": p in EARLY_SIGNAL_PLANETS,
            "verdict": "Sector likely increasing" if strong else "No signal",
        })

    return {
        "sectors": results,
        "note": (
            "Sector labels are a placeholder default, not verified against your "
            "real sector-wise sheet — replace PLANET_SECTORS in sector_engine.py "
            "once you have the actual mapping. Strength detection itself is real."
        ),
    }
