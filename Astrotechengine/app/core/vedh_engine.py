"""
Vedh Engine — SBC (Sarvatobhadra Chakra) Vedh calculation.
From document:
  27 Nakshatra circular chakra.
  Vedh types: Bam (Left), Samukh, Dakshin (Right).
  Sun, Moon, Rahu, Ketu → 3 direction Vedh.
  Other planets → 1 Vedh.
  Retrograde → Dakshin Vedh.
  Shubh Vedh on Moon → Mandi.
  Ashubh Vedh on Moon → Teji.
  Vedh > Aspect (higher priority).
  Agni planets (Sun, Mars, Ketu) doing vedh while sitting in a Jaltarva rashi
  (4/8/12) reverse their vedh's usual effect.
"""
from .config import BENEFIC_PLANETS, MALEFIC_PLANETS, SBC_SECTORS, JALTARVA_RASHI
from .nakshatra_engine import calculate_nakshatra

AGNI_VEDH_PLANETS = {"sun", "mars", "ketu"}


def get_sbc_sector(nakshatra: int) -> str:
    """Returns SBC direction sector for a given nakshatra."""
    for sector, nak_range in SBC_SECTORS.items():
        if nakshatra in nak_range:
            return sector
    return "Unknown"


def vedh_score(planets: dict) -> dict:
    """
    Calculates Vedh score based on nakshatra overlap with Moon.
    planets: dict with each planet having 'degree' (and 'rashi' if the
    Agni-in-Jaltarva reversal check should apply).
    Returns dict with 'score', 'vedh_list'.
    """
    moon_nak = calculate_nakshatra(planets["moon"]["degree"])
    score = 0
    vedh_list = []

    for p, data in planets.items():
        if p == "moon":
            continue
        p_nak = calculate_nakshatra(data["degree"])
        if p_nak != moon_nak:
            continue

        if p in BENEFIC_PLANETS:
            vedh_type, effect, delta = "Shubh", "Mandi", -3
        elif p in MALEFIC_PLANETS:
            vedh_type, effect, delta = "Ashubh", "Teji", 3
        else:
            vedh_list.append({"planet": p, "type": "Neutral", "effect": "Neutral"})
            continue

        reversed_by_agni = p in AGNI_VEDH_PLANETS and data.get("rashi") in JALTARVA_RASHI
        if reversed_by_agni:
            delta = -delta
            effect = "Teji" if effect == "Mandi" else "Mandi"

        score += delta
        entry = {"planet": p, "type": vedh_type, "effect": effect}
        if reversed_by_agni:
            entry["reversed_by"] = "Agni planet in Jaltarva rashi"
        vedh_list.append(entry)

    return {
        "score": score,
        "moon_nakshatra": moon_nak,
        "moon_sector": get_sbc_sector(moon_nak),
        "vedh_list": vedh_list,
    }
