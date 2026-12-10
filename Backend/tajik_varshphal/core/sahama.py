"""
Sahams — sensitive points (doc, Class 8).

Saham = A − B + C   (A, B = planet longitudes, C = Lagna / house cusp)
"If Lagna (C) falls between B and A, the result stands; if it does not, add
one sign (30°)" — applied to every saham ("always do b − a").
Day/night formulas use the Varsh Pravesh day/night (sunrise–sunset).
House cusps = Lagna degree + 30° per house ("cusp means Lagan ki degree").
"""

from __future__ import annotations

from typing import Dict

from tajik_varshphal.core.dignity import SIGN_LORD, SIGN_NAMES, is_day_chart

SAHAM_ORDER = ["Punya", "Raja", "Pitru", "Yasas", "Matru", "Putra", "Karma", "Roga", "Bandhu", "Mrityu",
               "Foreign", "Wealth", "Vivaha", "Karya Siddhi", "Prasav", "Vyapara", "Shatru"]

# Sahams whose activation is unwelcome ("negative wale saham weak ho to aacha hai")
NEGATIVE_SAHAMS = {"Roga", "Shatru", "Mrityu"}


def _norm(x: float) -> float:
    return x % 360.0


def _between(b: float, a: float, c: float) -> bool:
    """True if c lies on the zodiacal arc going forward from b to a."""
    return (c - b) % 360 <= (a - b) % 360


def saham(a: float, b: float, c: float) -> tuple[float, bool]:
    value = a - b + c
    added = not _between(b, a, c)
    if added:
        value += 30.0
    return _norm(value), added


def _result(name, formula, lon, added):
    lon = _norm(lon)
    sign = int(lon // 30) + 1
    deg_in = lon % 30
    d = int(deg_in)
    m = int(round((deg_in - d) * 60))
    if m == 60:
        d, m = d + 1, 0
    return {"name": f"{name} Sahama", "short": name, "formula": formula + (" (+30°)" if added else ""),
            "longitude": lon, "sign": sign, "sign_name": SIGN_NAMES[sign], "deg": d, "min": m, "sec": 0}


def compute_all_sahamas(chart) -> Dict[str, dict]:
    L = chart.lagna_degree % 360
    p = {k: v.longitude for k, v in chart.planets.items()}
    day = is_day_chart(chart)
    cusp = lambda h: _norm(L + (h - 1) * 30)                     # noqa: E731
    lord = lambda h: SIGN_LORD[((chart.lagna_sign + h - 2) % 12) + 1]  # noqa: E731

    def dn(name, d_ab, n_ab, c=L, c_name="Lagna"):
        (a, an), (b, bn) = d_ab if day else n_ab
        lon, added = saham(p.get(a, a) if isinstance(a, str) else a, p.get(b, b) if isinstance(b, str) else b, c)
        return _result(name, f"{'Day' if day else 'Night'}: {an} − {bn} + {c_name}", lon, added)

    out: Dict[str, dict] = {}
    out["Punya"] = dn("Punya", (("Moon", "Moon"), ("Sun", "Sun")), (("Sun", "Sun"), ("Moon", "Moon")))
    punya = out["Punya"]["longitude"]
    out["Raja"] = dn("Raja", (("Saturn", "Saturn"), ("Sun", "Sun")), (("Sun", "Sun"), ("Saturn", "Saturn")))
    out["Pitru"] = {**out["Raja"], "name": "Pitru Sahama", "short": "Pitru"}
    out["Yasas"] = dn("Yasas", (("Jupiter", "Jupiter"), (punya, "Punya")), ((punya, "Punya"), ("Jupiter", "Jupiter")))
    out["Matru"] = dn("Matru", (("Moon", "Moon"), ("Venus", "Venus")), (("Venus", "Venus"), ("Moon", "Moon")))
    lon, added = saham(p["Jupiter"], p["Moon"], L)
    out["Putra"] = _result("Putra", "Jupiter − Moon + Lagna", lon, added)
    out["Karma"] = dn("Karma", (("Mars", "Mars"), ("Mercury", "Mercury")), (("Mercury", "Mercury"), ("Mars", "Mars")))
    out["Roga"] = dn("Roga", (("Saturn", "Saturn"), ("Moon", "Moon")), (("Moon", "Moon"), ("Saturn", "Saturn")))
    out["Bandhu"] = dn("Bandhu", (("Mercury", "Mercury"), ("Moon", "Moon")), (("Moon", "Moon"), ("Mercury", "Mercury")))
    lon, added = saham(cusp(8), p["Moon"], p["Saturn"])
    out["Mrityu"] = _result("Mrityu", "Cusp 8 − Moon + Saturn", lon, added)
    l9 = lord(9)
    lon, added = saham(cusp(9), p[l9], L)
    out["Foreign"] = _result("Foreign", f"Cusp 9 − {l9} (9th lord) + Lagna", lon, added)
    l2 = lord(2)
    lon, added = saham(cusp(2), p[l2], L)
    out["Wealth"] = _result("Wealth", f"Cusp 2 − {l2} (2nd lord) + Lagna", lon, added)
    lon, added = saham(p["Venus"], p["Saturn"], L)
    out["Vivaha"] = _result("Vivaha", "Venus − Saturn + Lagna", lon, added)
    lum = "Sun" if day else "Moon"
    dep = SIGN_LORD[chart.planets[lum].sign]
    lon, added = saham(p["Saturn"], p[lum], p[dep])
    out["Karya Siddhi"] = _result("Karya Siddhi", f"{'Day' if day else 'Night'}: Saturn − {lum} + {lum}'s depositor ({dep})", lon, added)
    out["Prasav"] = dn("Prasav", (("Jupiter", "Jupiter"), ("Mercury", "Mercury")), (("Mercury", "Mercury"), ("Jupiter", "Jupiter")))
    lon, added = saham(p["Mars"], p["Mercury"], L)
    out["Vyapara"] = _result("Vyapara", "Mars − Mercury + Lagna", lon, added)
    out["Shatru"] = dn("Shatru", (("Mars", "Mars"), ("Saturn", "Saturn")), (("Saturn", "Saturn"), ("Mars", "Mars")))
    return {k: out[k] for k in SAHAM_ORDER}
