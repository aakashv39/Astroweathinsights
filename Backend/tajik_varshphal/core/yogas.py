"""
The 16 Tajik yogas (doc, Classes 4–7).

Built from four components (Class 4): speed of planets, Tajik aspects,
deeptansh, and placement. Speed order, fastest first:
Moon, Mercury, Venus, Sun, Mars, Jupiter, Saturn.

Generic yogas (any planets): Iqbaal, Induvaar, Itthasala, Ishraf, Nakta,
Yamaya, Manahoo, Duruf.
Lagnesh–Karesh yogas (Lagnesh with the lord of the house being judged):
Kamboola, Gairi-Kamboola, Khallasar, Radda, Dupallai Kuttha, Duttakutir,
Shubh Tambir, Kuttha — evaluated for every house lord.

Every yoga is returned as a dict:
  {name, nature: supportive|challenging, planets, text, quality?, days?, house?}
"""

from __future__ import annotations

from tajik_varshphal.core.aspects import CATEGORY_LABEL, INIMICAL, category, deeptansh_limit, tajik_aspect
from tajik_varshphal.core.dignity import (
    HOUSE_TOPICS, PLANETS7, SPEED_ORDER, house_of, in_enemy_sign, in_friend_sign, is_combust,
    is_debilitated, is_exalted, is_moolatrikona, is_own_sign, lord_of_house,
)

SUPPORTIVE = "supportive"
CHALLENGING = "challenging"


# ── helpers ────────────────────────────────────────────────────────────────
def _fast_slow(a: str, b: str) -> tuple[str, str]:
    return (a, b) if SPEED_ORDER.index(a) < SPEED_ORDER.index(b) else (b, a)


def _dignified(chart, n: str) -> bool:
    p = chart.planets[n]
    return is_exalted(n, p.sign) or is_own_sign(n, p.sign) or is_moolatrikona(n, p.sign, p.degree)


def is_strong(chart, bala, n: str) -> bool:
    """Bali: Poorna Bali or better by PVB, or exalted / own / moolatrikona — and not combust."""
    return (bala[n]["VB"] > 10 or _dignified(chart, n)) and not is_combust(chart, n)


def is_weak(chart, bala, n: str) -> bool:
    """Nirbali by PVB, debilitated, or combust."""
    p = chart.planets[n]
    return bala[n]["VB"] <= 5 or is_debilitated(n, p.sign) or is_combust(chart, n)


def _house(chart, n: str) -> int:
    return house_of(chart.lagna_sign, chart.planets[n].sign)


def itthasala(chart, a: str, b: str) -> dict | None:
    """Itthasala between a and b (Class 4).
    Vartaman: Tajik aspect, within deeptansh, faster planet at a lower degree.
    Poorna: the same with the gap under 1°.
    Bhavishya (future): faster planet above 29° and the slower one in the next sign.
    No Itthasala if the faster planet is retrograde; a retrograde slower planet makes it strong."""
    if a == b or a not in PLANETS7 or b not in PLANETS7:
        return None
    fast, slow = _fast_slow(a, b)
    pf, ps = chart.planets[fast], chart.planets[slow]
    if pf.retro:
        return None
    asp = tajik_aspect(chart, fast, slow)
    if asp and asp["active"] and pf.degree < ps.degree:
        gap = ps.degree - pf.degree
        kind = "Poorna" if gap < 1 else "Vartaman"
        return {"fast": fast, "slow": slow, "kind": kind, "category": asp["category"], "gap": gap,
                "strong": ps.retro, "days": gap * 12}
    if pf.degree > 29 and (ps.sign - pf.sign) % 12 == 1:
        gap = (30 - pf.degree) + ps.degree
        return {"fast": fast, "slow": slow, "kind": "Bhavishya", "category": "open_enemy", "gap": gap,
                "strong": ps.retro, "days": gap * 12}
    return None


def ishraf(chart, a: str, b: str) -> dict | None:
    """Ishraf (Class 5): reverse of Itthasala — Tajik aspect within deeptansh and the
    faster planet more than 1° ahead of the slower one."""
    if a == b or a not in PLANETS7 or b not in PLANETS7:
        return None
    fast, slow = _fast_slow(a, b)
    asp = tajik_aspect(chart, fast, slow)
    pf, ps = chart.planets[fast], chart.planets[slow]
    if asp and asp["active"] and pf.degree > ps.degree + 1:
        return {"fast": fast, "slow": slow, "category": asp["category"], "gap": pf.degree - ps.degree}
    return None


def _link(chart, x: str, c: str):
    """Itthasala/Ishraf between x and mediator c, as ('I'|'S', data) or None."""
    it = itthasala(chart, x, c)
    if it and it["kind"] != "Bhavishya":
        return "I", it
    sh = ishraf(chart, x, c)
    return ("S", sh) if sh else None


def _quality_from_dignity(chart, bala, names) -> str:
    if all(_dignified(chart, n) for n in names):
        return "very strong"
    if any(is_debilitated(n, chart.planets[n].sign) or bala[n]["VB"] <= 5 for n in names):
        return "inferior"
    return "medium"


def _y(name, nature, planets, text, **extra) -> dict:
    return {"name": name, "nature": nature, "planets": list(planets), "text": text, **extra}


# ── generic yogas ──────────────────────────────────────────────────────────
def iqbaal(chart) -> dict | None:
    houses = {_house(chart, n) for n in PLANETS7}
    if houses <= {1, 2, 4, 5, 7, 10, 11}:
        return _y("Iqbaal Yog", SUPPORTIVE, PLANETS7,
                  "All planets occupy Kendra and Panaphara houses (excluding the 8th) — the yoga of success, "
                  "happiness, energy, growth, prosperity, status and wealth.")
    return None


def induvaar(chart) -> dict | None:
    houses = {_house(chart, n) for n in PLANETS7}
    if houses <= {3, 6, 9, 12}:
        return _y("Induvaar Yog", CHALLENGING, PLANETS7,
                  "All planets occupy Apoklima houses (3, 6, 9, 12) — a negative yoga: distance from family, "
                  "loss of wealth or status, mental tension, quarrels and trouble from authorities.")
    return None


def _cat_quality(cat: str) -> str:
    return ("Friendly aspect — the quality of the outcome will be good." if cat in ("open_friend", "hidden_friend")
            else "Inimical aspect — the outcome is achieved, though its quality is not as good.")


def all_itthasalas(chart) -> list[dict]:
    out = []
    for i, a in enumerate(PLANETS7):
        for b in PLANETS7[i + 1:]:
            it = itthasala(chart, a, b)
            if it:
                out.append(it)
    return out


def all_ishrafs(chart) -> list[dict]:
    out = []
    for i, a in enumerate(PLANETS7):
        for b in PLANETS7[i + 1:]:
            sh = ishraf(chart, a, b)
            if sh:
                out.append(sh)
    return out


def nakta_yamaya(chart) -> list[dict]:
    """Nakta (Class 5): A and B have no aspect (2/12 or 6/8); a faster third planet C,
    within deeptansh of both, links them by Itthasala (or Ishraf — mixed variants).
    Moon cannot be A or B but can be C. Yamaya (Class 6): same, with C slower than both;
    Saturn can be C but not A or B."""
    out = []
    quality = {("I", "I"): "both links are Itthasala — good results",
               ("I", "S"): "one Itthasala and one Ishraf — result with a little difficulty",
               ("S", "I"): "one Itthasala and one Ishraf — result with a little difficulty",
               ("S", "S"): "both links are Ishraf — result quality will be low"}
    for i, a in enumerate(PLANETS7):
        for b in PLANETS7[i + 1:]:
            if category(chart.planets[a].sign, chart.planets[b].sign) is not None:
                continue
            for c in PLANETS7:
                if c in (a, b):
                    continue
                la, lb = _link(chart, a, c), _link(chart, b, c)
                if not (la and lb):
                    continue
                ia, ib, ic = (SPEED_ORDER.index(x) for x in (a, b, c))
                kinds = (la[0], lb[0])
                if ic < ia and ic < ib and "Moon" not in (a, b):
                    out.append(_y("Nakta Yog", SUPPORTIVE, (a, c, b),
                                  f"{a} and {b} do not aspect each other; the faster {c} links them. "
                                  f"The matter is achieved through a third person; {quality[kinds]}.",
                                  quality=quality[kinds]))
                elif ic > ia and ic > ib and "Saturn" not in (a, b) and "Moon" not in (a, b):
                    out.append(_y("Yamaya Yog", SUPPORTIVE, (a, c, b),
                                  f"{a} and {b} do not aspect each other; the slower {c} links them. "
                                  f"The matter is achieved with difficulty and delay; {quality[kinds]}.",
                                  quality=quality[kinds]))
    return out


def manahoo(chart, it: dict) -> dict | None:
    """Class 6: an Itthasala is destroyed when Saturn or Mars forms an inimical aspect,
    within deeptansh, with either planet (if Mars/Saturn is one of the pair, check the other)."""
    pair = {it["fast"], it["slow"]}
    for k in ("Saturn", "Mars"):
        if k in pair:
            continue
        for m in pair:
            asp = tajik_aspect(chart, k, m)
            if asp and asp["active"] and asp["category"] in INIMICAL:
                return _y("Manahoo Yog", CHALLENGING, (it["fast"], it["slow"], k),
                          f"The Itthasala {it['fast']} – {it['slow']} is spoiled by {k}'s inimical aspect on {m}: "
                          f"unfavourable results such as failure or fear from enemies.")
    return None


def duruf(chart, it: dict) -> dict | None:
    """Class 7: a planet in 6/8/12 that is debilitated, in an enemy's sign, retrograde or
    combust, in Itthasala with another similarly afflicted planet — powerless for good results."""
    def afflicted(n):
        p = chart.planets[n]
        return _house(chart, n) in (6, 8, 12) and (
            is_debilitated(n, p.sign) or in_enemy_sign(n, p.sign) or p.retro or is_combust(chart, n))
    if afflicted(it["fast"]) and afflicted(it["slow"]):
        return _y("Duruf Yog", CHALLENGING, (it["fast"], it["slow"]),
                  f"{it['fast']} and {it['slow']} are both afflicted in dusthana houses and in Itthasala — "
                  f"powerless to give good results.")
    return None


# ── Lagnesh–Karesh yogas ───────────────────────────────────────────────────
def _connected_to_any(chart, n: str) -> bool:
    return any((a := tajik_aspect(chart, n, o)) and a["active"] for o in PLANETS7 if o != n)


def lagnesh_karesh(chart, bala, house: int) -> dict:
    """All yogas between the Lagnesh and the lord of `house` (the Karesh)."""
    L = lord_of_house(chart.lagna_sign, 1)
    K = lord_of_house(chart.lagna_sign, house)
    res = {"house": house, "topic": HOUSE_TOPICS[house], "lagnesh": L, "karesh": K, "yogas": [], "itthasala": None, "ishraf": None}
    if L == K:
        return res
    it = itthasala(chart, L, K)
    sh = ishraf(chart, L, K)
    res["itthasala"], res["ishraf"] = it, sh
    Y = res["yogas"]

    if it:
        Y.append(_y(f"{it['kind']} Itthasala", SUPPORTIVE, (it["fast"], it["slow"]),
                    f"Lagnesh {L} and {K} (lord of house {house}) form a {it['kind']} Itthasala "
                    f"({CATEGORY_LABEL[it['category']].lower()}, {it['gap']:.2f}° apart"
                    f"{', strong — slower planet retrograde' if it['strong'] else ''}). "
                    f"{_cat_quality(it['category'])}"
                    + (" Work will be done, with some delay." if it["kind"] == "Bhavishya" else ""),
                    house=house, days=it["days"]))
        moon_links = [m for m in (L, K) if "Moon" not in (L, K) and (mi := itthasala(chart, "Moon", m)) and mi["kind"] != "Bhavishya"]
        if moon_links:
            q = _quality_from_dignity(chart, bala, (L, K))
            Y.append(_y("Kamboola Yog", SUPPORTIVE, ("Moon", L, K),
                        f"The Moon further forms Itthasala with {', '.join(moon_links)} — a very powerful yoga; "
                        f"quality: {q}.", house=house, quality=q))
        mh = manahoo(chart, it)
        if mh:
            Y.append({**mh, "house": house})
        if any(in_enemy_sign(n, chart.planets[n].sign) or is_combust(chart, n) for n in (L, K)):
            bad = [n for n in (L, K) if in_enemy_sign(n, chart.planets[n].sign) or is_combust(chart, n)]
            Y.append(_y("Radda Yog", CHALLENGING, (L, K),
                        f"{' and '.join(bad)} {'is' if len(bad) == 1 else 'are'} in an enemy's sign or combust — "
                        f"the Itthasala is broken and the work does not get done.", house=house))
        moon = chart.planets["Moon"]
        if "Moon" not in (L, K) and moon.degree < 29:
            nxt = moon.sign % 12 + 1
            occupants = [n for n in PLANETS7 if chart.planets[n].sign == nxt]
            empty_or_weak = not occupants or all(is_weak(chart, bala, n) for n in occupants)
            moon_blind = any(category(moon.sign, chart.planets[n].sign) is None for n in (L, K))
            if empty_or_weak and moon_blind:
                Y.append(_y("Khallasar Yog", CHALLENGING, ("Moon", L, K),
                            "The Moon is in a 2/12 or 6/8 position to the Itthasala planets with an empty or weak "
                            "sign ahead of it — a negative yoga that cancels the Itthasala.", house=house))
        fast, slow = it["fast"], it["slow"]
        pf = chart.planets[fast]
        if (is_strong(chart, bala, slow) and bala[fast]["VB"] <= 5 and not pf.retro
                and not is_combust(chart, fast) and not in_enemy_sign(fast, pf.sign)):
            Y.append(_y("Dupallai Kuttha Yog", SUPPORTIVE, (fast, slow),
                        f"The slower {slow} is strong while the faster {fast} is weak but clean — "
                        f"results of a normal category (around 70%).", house=house))
        if is_weak(chart, bala, L) and is_weak(chart, bala, K):
            helpers = [s for s in PLANETS7 if s not in (L, K) and is_strong(chart, bala, s)
                       and any((x := itthasala(chart, m, s)) and x["kind"] != "Bhavishya" for m in (L, K))]
            if helpers:
                Y.append(_y("Duttakutir Yog", SUPPORTIVE, (L, K, helpers[0]),
                            f"Both Lagnesh and Karesh are weak, but one of them forms Itthasala with the strong "
                            f"{helpers[0]} — success comes with the help of a third person.", house=house))
        dr = duruf(chart, it)
        if dr:
            Y.append({**dr, "house": house})
    else:
        pk = chart.planets[K]
        if pk.degree >= 29 and SPEED_ORDER.index(K) < SPEED_ORDER.index(L):
            nxt = pk.sign % 12 + 1
            pl = chart.planets[L]
            forms = category(nxt, pl.sign) is not None and pl.degree <= deeptansh_limit(K, L)
            strong_there = [n for n in PLANETS7 if n != K and chart.planets[n].sign == nxt and is_strong(chart, bala, n)]
            if forms and strong_there:
                Y.append(_y("Shubh Tambir Yog", SUPPORTIVE, (K, L, strong_there[0]),
                            f"{K} is at {pk.degree:.1f}°; on entering the next sign it forms Itthasala with the Lagnesh, "
                            f"with the strong {strong_there[0]} there — success, but with delay.", house=house))

    if sh:
        Y.append(_y("Ishraf Yog", CHALLENGING, (sh["fast"], sh["slow"]),
                    f"Lagnesh {L} and {K} are separating (Ishraf, {sh['gap']:.2f}°) — distance from the people and "
                    f"matters of house {house} ({HOUSE_TOPICS[house]}).", house=house))

    kp = {1, 2, 4, 5, 7, 10, 11}
    if _house(chart, L) in kp and _house(chart, K) in kp and bala[L]["VB"] > 10 and bala[K]["VB"] > 10:
        Y.append(_y("Kuttha Yog", SUPPORTIVE, (L, K),
                    f"Lagnesh {L} and {K} are both in Kendra/Panaphara and strong in Panch-Vargiya Bala — success.",
                    house=house))

    moon = chart.planets["Moon"]
    if it and moon.degree >= 29 and "Moon" not in (L, K):
        own_exalt_debil = is_own_sign("Moon", moon.sign) or is_exalted("Moon", moon.sign) or is_debilitated("Moon", moon.sign)
        if not own_exalt_debil and not _connected_to_any(chart, "Moon"):
            nxt = moon.sign % 12 + 1
            for n in (L, K):
                pn = chart.planets[n]
                if pn.sign == nxt and _dignified(chart, n) and pn.degree <= deeptansh_limit("Moon", n):
                    Y.append(_y("Gairi-Kamboola Yog", SUPPORTIVE, ("Moon", n),
                                f"The unconnected Moon at {moon.degree:.1f}° enters the next sign and forms Itthasala "
                                f"with the powerful {n} — a strong supportive yoga.", house=house))
                    break
    return res


# ── master ─────────────────────────────────────────────────────────────────
def evaluate_yogas(chart, bala) -> dict:
    """{'generic': [yoga...], 'houses': {house: lagnesh_karesh(...)}, 'itthasalas': [...], 'ishrafs': [...]}"""
    generic = [y for y in (iqbaal(chart), induvaar(chart)) if y]
    itts = all_itthasalas(chart)
    ishs = all_ishrafs(chart)
    for it in itts:
        generic.append(_y(f"{it['kind']} Itthasala", SUPPORTIVE, (it["fast"], it["slow"]),
                          f"{it['fast']} applies to {it['slow']} ({CATEGORY_LABEL[it['category']].lower()}, "
                          f"{it['gap']:.2f}° apart{'; strong — slower planet retrograde' if it['strong'] else ''}). "
                          f"{_cat_quality(it['category'])}", days=it["days"]))
        for extra in (manahoo(chart, it), duruf(chart, it)):
            if extra:
                generic.append(extra)
    for sh in ishs:
        generic.append(_y("Ishraf Yog", CHALLENGING, (sh["fast"], sh["slow"]),
                          f"{sh['fast']} has moved {sh['gap']:.2f}° past {sh['slow']} — the matter is separating or "
                          f"already passed."))
    generic += nakta_yamaya(chart)

    for y in generic:
        touched = [nd for nd in ("Rahu", "Ketu")
                   if any((chart.planets[nd].sign - chart.planets[p].sign) % 12 in (0, 4, 6, 8) for p in y["planets"])]
        if touched and y["nature"] == SUPPORTIVE:
            y["rahu_ketu"] = f"{' and '.join(touched)} touch{'es' if len(touched) == 1 else ''} the planets involved — results somewhat reduced."

    houses = {h: lagnesh_karesh(chart, bala, h) for h in range(2, 13)}
    return {"generic": generic, "houses": houses, "itthasalas": itts, "ishrafs": ishs}
