"""
Yog Engine — Khatri Yog detection.

Per the trading document (as clarified):
  Paap (malefic) Khatri Yog: Moon near 2+ malefics -> Teji (bullish).
  Shubh (benefic) Khatri Yog: Moon near 2+ benefics -> Mandi (bearish).
  If Budh (Mercury) is also near the Moon, whichever yog is active reverses
  (e.g. Budh joining a Paap Khatri Yog turns the expected Teji into Mandi).
  This yog recurs roughly once every 15-20 days.
  Two measurement types exist: Bhav-based (house) and Degree-based (exact
  longitude, within a tight orb) -- only Degree-based is implemented here;
  Bhav-based needs ascendant/house-cusp data this engine doesn't compute.
"""
from .config import MALEFIC_PLANETS, BENEFIC_PLANETS

KHATRI_ORB = 10  # degrees


def _planets_near_moon(planets: dict, moon_deg: float, candidates: list) -> list:
    near = []
    for p in candidates:
        if p not in planets:
            continue
        diff = abs(planets[p]["degree"] - moon_deg)
        diff = min(diff, 360 - diff)
        if diff < KHATRI_ORB:
            near.append(p)
    return near


def pap_khatri_yog(planets: dict) -> dict:
    """
    Checks both Khatri Yogs (degree-based).
    planets: dict of planet data, each having 'degree' (and optionally
    'retrograde', unused here).
    """
    moon_deg = planets["moon"]["degree"]

    malefics_near = _planets_near_moon(planets, moon_deg, MALEFIC_PLANETS)
    benefics_near = _planets_near_moon(planets, moon_deg, BENEFIC_PLANETS)

    budh_involved = False
    if "mercury" in planets:
        diff = abs(planets["mercury"]["degree"] - moon_deg)
        diff = min(diff, 360 - diff)
        budh_involved = diff < KHATRI_ORB

    paap_active = len(malefics_near) >= 2
    # If both conditions coincidentally hold at once (rare with a 10 deg orb
    # and only 3 benefics/6 malefics in play), Paap Khatri Yog takes priority.
    shubh_active = len(benefics_near) >= 2 and not paap_active

    yog_type = None
    score = 0
    if paap_active:
        yog_type = "Paap Khatri Yog"
        score = 3
    elif shubh_active:
        yog_type = "Shubh Khatri Yog"
        score = -3

    if yog_type and budh_involved:
        score = -score

    return {
        "active": bool(yog_type),
        "yog_type": yog_type,
        "score": score,
        "malefics_near_moon": malefics_near,
        "benefics_near_moon": benefics_near,
        "budh_involved": budh_involved,
        "paap_khatri_active": paap_active,
        "shubh_khatri_active": shubh_active,
    }
