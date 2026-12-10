"""
Tajik Drishti (doc, Class 1 & 2).

By sign distance (counting the planet's own sign as 1):
    5, 9   Open friend      (shubh, "dikhne wali mitrata")
    3, 11  Hidden friend    (shubh)
    1, 7   Open enemy
    4, 10  Hidden (secret) enemy
    2, 12, 6, 8  — NO aspect ("2nd house 9th house pe aspect nhi karta kyunki vo 8th hai")

Strict rule (Class 2): the aspect only counts when the degree gap is within the
deeptansh — (orb of planet 1 + orb of planet 2) / 2 — using degrees within sign.
Orbs: Sun 15, Moon 12, Mars 8, Mercury 7, Jupiter 9, Venus 7, Saturn 9.
Rahu/Ketu are not used for Tajik aspects; their influence (Class 7) is via
conjunction or 5/7/9 placement (see rahu_ketu_touch).
"""

from __future__ import annotations

from tajik_varshphal.core.dignity import DEEPTANSH, PLANETS7

CATEGORY_BY_DISTANCE = {5: "open_friend", 9: "open_friend", 3: "hidden_friend", 11: "hidden_friend",
                        1: "open_enemy", 7: "open_enemy", 4: "hidden_enemy", 10: "hidden_enemy"}
CATEGORY_LABEL = {"open_friend": "Open friendly", "hidden_friend": "Hidden friendly",
                  "open_enemy": "Open inimical", "hidden_enemy": "Hidden inimical"}
FRIENDLY = {"open_friend", "hidden_friend"}
INIMICAL = {"open_enemy", "hidden_enemy"}


def sign_distance(sign_from: int, sign_to: int) -> int:
    return (sign_to - sign_from) % 12 + 1


def category(sign_a: int, sign_b: int) -> str | None:
    """Tajik aspect category between two signs, or None (2/12, 6/8)."""
    return CATEGORY_BY_DISTANCE.get(sign_distance(sign_a, sign_b))


def deeptansh_limit(a: str, b: str) -> float:
    return (DEEPTANSH.get(a, 7) + DEEPTANSH.get(b, 7)) / 2.0


def tajik_aspect(chart, a: str, b: str) -> dict | None:
    """Aspect between planets a and b: None if the signs don't aspect;
    otherwise a dict with category, gap (degrees within sign), limit and active."""
    pa, pb = chart.planets[a], chart.planets[b]
    cat = category(pa.sign, pb.sign)
    if cat is None:
        return None
    gap = abs(pa.degree - pb.degree)
    limit = deeptansh_limit(a, b)
    return {"p1": a, "p2": b, "category": cat, "degree_diff": gap, "deeptansh_limit": limit, "active": gap <= limit}


def connected(chart, a: str, b: str) -> bool:
    """'Samband' — conjunction or Tajik aspect within deeptansh. Rahu/Ketu use rahu_ketu_touch."""
    if a == b:
        return False
    if a in ("Rahu", "Ketu") or b in ("Rahu", "Ketu"):
        node, other = (a, b) if a in ("Rahu", "Ketu") else (b, a)
        return rahu_ketu_touch(chart, node, other)
    asp = tajik_aspect(chart, a, b)
    return bool(asp and asp["active"])


def rahu_ketu_touch(chart, node: str, planet: str) -> bool:
    """Class 7: Rahu/Ketu 'normal connection like conjunction, 5, 7, 9 aspects'."""
    return sign_distance(chart.planets[node].sign, chart.planets[planet].sign) in (1, 5, 7, 9)


def aspects_sign(chart, planet: str, sign: int) -> bool:
    """Planet occupies or Tajik-aspects a sign (sign-based; used for houses / Lagna)."""
    if planet in ("Rahu", "Ketu"):
        return sign_distance(chart.planets[planet].sign, sign) in (1, 5, 7, 9)
    return category(chart.planets[planet].sign, sign) is not None


def analyze_chart_aspects(chart):
    """(active, inactive) aspects among the seven planets. Inactive = signs aspect but outside deeptansh."""
    active, inactive = [], []
    for i, a in enumerate(PLANETS7):
        for b in PLANETS7[i + 1:]:
            asp = tajik_aspect(chart, a, b)
            if asp:
                (active if asp["active"] else inactive).append(asp)
    return active, inactive
