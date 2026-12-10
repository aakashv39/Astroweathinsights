"""
Varshesh — Lord of the Year (doc, Class 3 + screenshots).

The Lord of the Year is chosen only from the five office-bearers (Pancha-adhikari):
    1) Birth-chart Lagnesh   2) Varsh (VF) Lagnesh   3) Munthesh
    4) Tri-Rashi Pati        5) Din-Ratri Pati

Rules:
  • Strongest by Panch-Vargiya Bala (VB) among them …
  • … that is NOT 2, 6, 8 or 12 from the VF Lagna ("other words, lagan pe aspect hona chaiye").
  • A planet with VB below 5 does not qualify.
  • Moon normally never becomes Lord of the Year → the next qualified planet does, except
        A) Cancer rising, Moon in the Lagna, Moon has the highest VB; or
        B) night Varsh Pravesh, Tri-Rashi Pati is the Moon, Moon strongest and aspecting the Lagna.
  • No office-bearer aspects the Lagna, or none has VB ≥ 5  → Munthesh is Lord of the Year.
  • Two planets with the same VB that both aspect the Lagna → the one holding more offices.

Tri-Rashi Pati — table by VF Lagna (day / night), from the notes' screenshot.
Din-Ratri Pati — day: lord of the Sun's sign; night: lord of the Moon's sign.
"""

from __future__ import annotations

from tajik_varshphal.core.aspects import aspects_sign
from tajik_varshphal.core.dignity import SIGN_LORD, house_of, is_day_chart

TRI_RASHI_PATI = {
    1: ("Sun", "Jupiter"), 2: ("Venus", "Moon"), 3: ("Saturn", "Mercury"), 4: ("Venus", "Mars"),
    5: ("Jupiter", "Sun"), 6: ("Moon", "Venus"), 7: ("Mercury", "Saturn"), 8: ("Mars", "Venus"),
    9: ("Saturn", "Saturn"), 10: ("Mars", "Mars"), 11: ("Jupiter", "Jupiter"), 12: ("Moon", "Moon"),
}

OFFICES = ["Birth-chart Lagnesh", "Varsh Lagnesh", "Munthesh", "Tri-Rashi Pati", "Din-Ratri Pati"]


def tri_rashi_pati(vf_lagna: int, day: bool) -> str:
    d, n = TRI_RASHI_PATI[vf_lagna]
    return d if day else n


def din_ratri_pati(varsh_chart, day: bool) -> str:
    luminary = "Sun" if day else "Moon"
    return SIGN_LORD[varsh_chart.planets[luminary].sign]


def find_varshesh(varsh_chart, natal_chart, bala: dict, munthesh: str) -> dict:
    """Returns {varshesh, reason, day, office_bearers: [...], candidates: {...}}."""
    day = is_day_chart(varsh_chart)
    lagna = varsh_chart.lagna_sign
    holders = {
        "Birth-chart Lagnesh": SIGN_LORD[natal_chart.lagna_sign],
        "Varsh Lagnesh": SIGN_LORD[lagna],
        "Munthesh": munthesh,
        "Tri-Rashi Pati": tri_rashi_pati(lagna, day),
        "Din-Ratri Pati": din_ratri_pati(varsh_chart, day),
    }

    cand: dict[str, dict] = {}
    for office in OFFICES:
        planet = holders[office]
        c = cand.setdefault(planet, {"offices": [], "vb": bala[planet]["VB"],
                                     "house": house_of(lagna, varsh_chart.planets[planet].sign)})
        c["offices"].append(office)
    for planet, c in cand.items():
        c["aspects_lagna"] = aspects_sign(varsh_chart, planet, lagna)   # not 2/6/8/12
        c["vb_ok"] = c["vb"] >= 5.0
        c["qualified"] = c["aspects_lagna"] and c["vb_ok"]

    def result(planet, reason):
        for p, c in cand.items():
            c["selected"] = p == planet
        return {"varshesh": planet, "reason": reason, "day": day, "holders": holders, "candidates": cand}

    if not any(c["aspects_lagna"] for c in cand.values()):
        return result(munthesh, "No office-bearer aspects the Varsh Lagna, so the Munthesh becomes Lord of the Year.")

    qualified = [(p, c) for p, c in cand.items() if c["qualified"]]
    if not qualified:
        return result(munthesh, "No office-bearer has Viswa Bala of 5 or more while aspecting the Lagna, "
                                "so the Munthesh becomes Lord of the Year.")

    max_vb = max(c["vb"] for c in cand.values())
    moon = cand.get("Moon")
    moon_allowed = False
    if moon and moon["qualified"]:
        moon_in_lagna = varsh_chart.planets["Moon"].sign == lagna
        cond_a = lagna == 4 and moon_in_lagna and moon["vb"] >= max_vb
        cond_b = (not day) and holders["Tri-Rashi Pati"] == "Moon" and moon["vb"] >= max_vb and moon["aspects_lagna"]
        moon_allowed = cond_a or cond_b

    pool = [(p, c) for p, c in qualified if p != "Moon" or moon_allowed]
    if not pool:
        return result(munthesh, "Only the Moon qualified, and the Moon cannot be Lord of the Year here, "
                                "so the Munthesh becomes Lord of the Year.")

    pool.sort(key=lambda pc: (round(pc[1]["vb"], 2), len(pc[1]["offices"])), reverse=True)
    winner, wc = pool[0]
    reason = (f"{winner} is the strongest qualified office-bearer (Viswa Bala {wc['vb']:.2f}, "
              f"aspecting the Varsh Lagna from house {wc['house']}).")
    if len(pool) > 1 and round(pool[1][1]["vb"], 2) == round(wc["vb"], 2):
        reason += f" It ties with {pool[1][0]} on strength but holds more offices."
    if "Moon" in cand and cand["Moon"]["qualified"] and not moon_allowed and cand["Moon"]["vb"] >= wc["vb"]:
        reason += " The Moon was stronger but, by rule, the Moon does not become Lord of the Year here."
    if winner == "Moon":
        reason = "The Moon meets the special conditions and is the strongest — it becomes Lord of the Year."
    return result(winner, reason)
