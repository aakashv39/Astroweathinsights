"""
Panch-Vargiya Bala (five-fold strength) — "very important" (doc, Class 2).

Components (doc screenshot): 1) Kshetra 2) Uchcha 3) Hudda 4) Drekkana 5) Navamsa.
"Sab ko add karne mein ek bal milta hai, usko divide by 4 karo to Viswa Bal":
    Z = A + B + C + D + E,   VB (Viswa Bala) = Z / 4      (max 20)

Classification (doc screenshot):
    VB > 15     Prakrami      (extraordinarily strong)
    10 – 15     Poorna Bali   (fully strong)
    5 – 10      Madhyam Bali  (medium strong)
    0 – 5       Nirbali       (weak)

Component scoring — the notes defer to Jagannatha Hora for the numbers, so the
classical Tajika values are used, which reproduce JHora exactly (verified on a
real chart: all seven planets match to 0.01):
    Kshetra   own 30  · friend 15   · otherwise 7.5    (sign lord)
    Uchcha    (180 − distance from deep exaltation) / 9  (0 … 20)
    Hudda     own 15  · friend 7.5  · otherwise 3.75   (term lord, HUDDA table)
    Drekkana  own 10  · friend 5    · otherwise 2.5    (Parashari drekkana lord)
    Navamsa   own 5   · friend 2.5  · otherwise 1.25   (navamsa lord)
"""

from __future__ import annotations

from typing import Dict

from tajik_varshphal.core.dignity import DEEP_EXALTATION, HUDDA, PLANETS7, SIGN_LORD, relation

_FULL = {"kshetra": 30.0, "hudda": 15.0, "drekkana": 10.0, "navamsa": 5.0}


def _rel_points(planet: str, lord: str, full: float) -> float:
    r = relation(planet, lord)
    return full if r == "own" else full / 2 if r == "friend" else full / 4


def hudda_lord(sign: int, degree: float) -> str:
    return next(lord for lord, end in HUDDA[sign] if degree < end)


def drekkana_sign(sign: int, degree: float) -> int:
    return ((sign - 1 + 4 * int(degree // 10)) % 12) + 1


def navamsa_sign(sign: int, degree: float) -> int:
    return ((sign - 1) * 9 + int(degree / (30.0 / 9.0))) % 12 + 1


def uchcha_points(name: str, longitude: float) -> float:
    d = abs(longitude - DEEP_EXALTATION[name]) % 360
    d = 360 - d if d > 180 else d
    return (180.0 - d) / 9.0


def classify_vb(vb: float) -> tuple[str, str]:
    """(name, meaning) per the doc's bands."""
    if vb > 15:
        return "Prakrami", "Extraordinarily strong"
    if vb > 10:
        return "Poorna Bali", "Fully strong"
    if vb > 5:
        return "Madhyam Bali", "Medium strong"
    return "Nirbali", "Weak"


def panch_vargiya_bala(chart) -> Dict[str, Dict]:
    """Return {planet: {kshetra, uchcha, hudda, drekkana, navamsa, Z, VB, band, meaning, lords}} for the 7 planets."""
    out: Dict[str, Dict] = {}
    for name in PLANETS7:
        p = chart.planets[name]
        s, d = p.sign, p.degree
        lords = {
            "kshetra": SIGN_LORD[s],
            "hudda": hudda_lord(s, d),
            "drekkana": SIGN_LORD[drekkana_sign(s, d)],
            "navamsa": SIGN_LORD[navamsa_sign(s, d)],
        }
        A = _rel_points(name, lords["kshetra"], _FULL["kshetra"])
        B = uchcha_points(name, p.longitude)
        C = _rel_points(name, lords["hudda"], _FULL["hudda"])
        D = _rel_points(name, lords["drekkana"], _FULL["drekkana"])
        E = _rel_points(name, lords["navamsa"], _FULL["navamsa"])
        Z = A + B + C + D + E
        VB = Z / 4.0
        band, meaning = classify_vb(VB)
        out[name] = {
            "kshetra": A, "uchcha": B, "hudda": C, "drekkana": D, "navamsa": E,
            "Z": Z, "VB": VB, "band": band, "meaning": meaning, "lords": lords,
            # legacy keys kept for older callers
            "A": A, "B": B, "C": C, "D": D, "E": E, "label": f"{band} ({meaning})",
        }
    return out
