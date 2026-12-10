"""
Saham strength and timing (doc, Class 8).

"Agar Saham aur Sahamesh strong hai to result milenge." A saham is strong when
its lord (sahamesh):
  1) is exalted, moolatrikona or in a friend's sign; is connected with a benefic,
     with the Varshesh, or with the birth chart (natal saham also strong)
  2) is strong in Panch-Vargiya Bala and in Harsha Bala
It gives bad results when the lord is
  3) in 6/8/12, malefic, or low in Panch-Vargiya Bala
  4) in Itthasala or conjunction with the 8th lord — the saham becomes weak.
"Birth chart mein koi Saham strong hai tabhi vo Varshphal mein strong aane pe result dega."
Negative sahams (Roga, Shatru, Mrityu) are better weak.

Timing ("Saham VarshPhal mein execute kab honge"): A = saham − sahamesh longitude,
larger minus smaller; the event falls between A × 0.9 and A × 1.1 days after Varsh Pravesh.
"""

from __future__ import annotations

from tajik_varshphal.core.aspects import connected
from tajik_varshphal.core.dignity import (
    NATURAL_BENEFICS, NATURAL_MALEFICS, SIGN_LORD, house_of, in_friend_sign, is_exalted, is_moolatrikona,
    is_own_sign,
)
from tajik_varshphal.core.sahama import NEGATIVE_SAHAMS
from tajik_varshphal.core.yogas import itthasala


def window_days(saham_lon: float, lord_lon: float) -> tuple[float, float, float]:
    a = abs(saham_lon - lord_lon)
    return a, round(a * 0.9, 1), round(a * 1.1, 1)


def _lord_score(chart, bala, harsha, name: str, varshesh: str | None) -> tuple[int, list[str], list[str]]:
    p = chart.planets[name]
    plus, minus = [], []
    if is_exalted(name, p.sign):
        plus.append("lord exalted")
    elif is_moolatrikona(name, p.sign, p.degree):
        plus.append("lord in moolatrikona")
    elif is_own_sign(name, p.sign):
        plus.append("lord in own sign")
    elif in_friend_sign(name, p.sign):
        plus.append("lord in a friend's sign")
    benefics = [b for b in NATURAL_BENEFICS if b != name and connected(chart, name, b)]
    if benefics:
        plus.append(f"connected with benefic {', '.join(benefics)}")
    if varshesh and varshesh != name and connected(chart, name, varshesh):
        plus.append(f"connected with the Varshesh ({varshesh})")
    if varshesh == name:
        plus.append("lord is the Varshesh")
    if bala[name]["VB"] > 10 and harsha[name]["score"] >= 10:
        plus.append("strong in Panch-Vargiya and Harsha Bala")

    h = house_of(chart.lagna_sign, p.sign)
    if h in (6, 8, 12):
        minus.append(f"lord in house {h}")
    if name in NATURAL_MALEFICS:
        minus.append("lord is a natural malefic")
    if bala[name]["VB"] <= 5:
        minus.append("lord weak in Panch-Vargiya Bala")
    eighth = SIGN_LORD[((chart.lagna_sign + 6) % 12) + 1]
    eighth_link = eighth != name and bool(itthasala(chart, name, eighth) or chart.planets[eighth].sign == p.sign)
    if eighth_link:
        minus.append(f"lord in Itthasala/conjunction with the 8th lord ({eighth}) — weakens the saham")
    # the 8th-lord link counts double: the notes single it out as making the saham weak
    return len(plus) - len(minus) - (1 if eighth_link else 0), plus, minus


def _grade(score: int) -> str:
    return "strong" if score >= 2 else "weak" if score <= -1 else "medium"


def analyse_sahams(varsh_chart, bala, harsha, sahams, varshesh, natal_chart=None, natal_sahams=None,
                   natal_bala=None, natal_harsha=None) -> dict:
    out = {}
    for key, sa in sahams.items():
        lord = SIGN_LORD[sa["sign"]]
        score, plus, minus = _lord_score(varsh_chart, bala, harsha, lord, varshesh)
        strength = _grade(score)
        natal_strength = None
        if natal_chart is not None and natal_sahams and natal_bala and natal_harsha and key in natal_sahams:
            nlord = SIGN_LORD[natal_sahams[key]["sign"]]
            ns, _, _ = _lord_score(natal_chart, natal_bala, natal_harsha, nlord, None)
            natal_strength = _grade(ns)
        a, d0, d1 = window_days(sa["longitude"], varsh_chart.planets[lord].longitude)
        gives_result = strength == "strong" and (natal_strength in (None, "strong", "medium"))
        out[key] = {
            "lord": lord, "strength": strength, "score": score, "plus": plus, "minus": minus,
            "natal_strength": natal_strength, "negative": key in NEGATIVE_SAHAMS,
            "gap": a, "window_days": (d0, d1), "gives_result": gives_result,
        }
    return out
