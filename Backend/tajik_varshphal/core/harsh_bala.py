"""
Harsha Bala (doc, Class 2 + screenshot): four factors, 5 points each, max 20
("20 points nhi milta hai" — a planet practically never gets all four).

    1) Position   — planet in its own Harsha house (Tajika: Sun 9, Moon 3,
                    Mars 6, Mercury 1, Jupiter 11, Venus 5, Saturn 12)
    2) Placement  — moolatrikona or own sign ("MLT, own sign")
    3) Gender     — male planet in a male (odd) sign / female planet in a female
                    (even) sign (Class 1: male planet in female rashi is weak,
                    female planet in male rashi is weak)
    4) Din-Ratri  — Varsh Pravesh by day: male planets gain; by night: female
                    planets gain (Class 2)

Strength (doc screenshot): 0 Nirbal · 5 Weak · 10 Moderate · 15+ Poorna Bali.
"""

from __future__ import annotations

from typing import Dict

from tajik_varshphal.core.dignity import (
    FEMALE_PLANETS, MALE_PLANETS, PLANETS7, house_of, is_day_chart, is_moolatrikona, is_own_sign,
)

HARSHA_HOUSE = {"Sun": 9, "Moon": 3, "Mars": 6, "Mercury": 1, "Jupiter": 11, "Venus": 5, "Saturn": 12}


def harsha_label(score: int) -> str:
    if score >= 15:
        return "Poorna Bali"
    if score >= 10:
        return "Moderate"
    if score >= 5:
        return "Weak"
    return "Nirbal"


def harsha_bala(chart) -> Dict[str, Dict]:
    day = is_day_chart(chart)
    out: Dict[str, Dict] = {}
    for name in PLANETS7:
        p = chart.planets[name]
        male_sign = p.sign % 2 == 1
        factors = {
            "position": 5 if house_of(chart.lagna_sign, p.sign) == HARSHA_HOUSE[name] else 0,
            "placement": 5 if (is_own_sign(name, p.sign) or is_moolatrikona(name, p.sign, p.degree)) else 0,
            "gender": 5 if ((name in MALE_PLANETS and male_sign) or (name in FEMALE_PLANETS and not male_sign)) else 0,
            "din_ratri": 5 if ((day and name in MALE_PLANETS) or (not day and name in FEMALE_PLANETS)) else 0,
        }
        score = sum(factors.values())
        out[name] = {"score": score, "label": harsha_label(score), "factors": factors}
    return out
