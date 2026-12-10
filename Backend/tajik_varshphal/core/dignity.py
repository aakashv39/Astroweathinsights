"""
Shared astrological reference data and helpers for the Tajik engine.

Source of truth: "Tajik VarshPhal_final.docx" (class notes, repo root).
Where the notes defer to standard (Parashari / Tajika-Neelakanthi) values —
e.g. exaltation points, Hudda (terms) table, friendship — the standard values
are used; the notes say "Parashar ke sare principles aap varshphal mein laga ge"
(Class 9). Panch-Vargiya values built on these tables reproduce Jagannatha Hora
exactly (see panch_vargiya.py).
"""

from __future__ import annotations

PLANETS7 = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
ALL_PLANETS = PLANETS7 + ["Rahu", "Ketu"]

SIGN_NAMES = {1: "Aries", 2: "Taurus", 3: "Gemini", 4: "Cancer", 5: "Leo", 6: "Virgo",
              7: "Libra", 8: "Scorpio", 9: "Sagittarius", 10: "Capricorn", 11: "Aquarius", 12: "Pisces"}
SIGN_LORD = {1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
             7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter"}
OWN_SIGNS = {"Sun": {5}, "Moon": {4}, "Mars": {1, 8}, "Mercury": {3, 6}, "Jupiter": {9, 12},
             "Venus": {2, 7}, "Saturn": {10, 11}}

EXALTATION_SIGN = {"Sun": 1, "Moon": 2, "Mars": 10, "Mercury": 6, "Jupiter": 4, "Venus": 12, "Saturn": 7}
DEBILITATION_SIGN = {p: (s + 5) % 12 + 1 for p, s in EXALTATION_SIGN.items()}
# Deep exaltation point (absolute sidereal longitude) — used by Uchcha Bala
DEEP_EXALTATION = {"Sun": 10.0, "Moon": 33.0, "Mars": 298.0, "Mercury": 165.0,
                   "Jupiter": 95.0, "Venus": 357.0, "Saturn": 200.0}
# Moolatrikona: sign and degree range (BPHS)
MOOLATRIKONA = {"Sun": (5, 0, 20), "Moon": (2, 4, 30), "Mars": (1, 0, 12), "Mercury": (6, 16, 20),
                "Jupiter": (9, 0, 10), "Venus": (7, 0, 15), "Saturn": (11, 0, 20)}

# Natural friendship (Parashari). One Tajik difference, verified against
# Jagannatha Hora's Pancha-vargeeya output: the Moon does not count Mercury
# as a friend.
FRIENDS = {"Sun": {"Moon", "Mars", "Jupiter"}, "Moon": {"Sun"}, "Mars": {"Sun", "Moon", "Jupiter"},
           "Mercury": {"Sun", "Venus"}, "Jupiter": {"Sun", "Moon", "Mars"},
           "Venus": {"Mercury", "Saturn"}, "Saturn": {"Mercury", "Venus"}}
ENEMIES = {"Sun": {"Venus", "Saturn"}, "Moon": set(), "Mars": {"Mercury"}, "Mercury": {"Moon"},
           "Jupiter": {"Mercury", "Venus"}, "Venus": {"Sun", "Moon"}, "Saturn": {"Sun", "Moon", "Mars"}}

# Hudda (terms) — Egyptian/Tajika table: (lord, end-degree) per sign
HUDDA = {
    1: [("Jupiter", 6), ("Venus", 12), ("Mercury", 20), ("Mars", 25), ("Saturn", 30)],
    2: [("Venus", 8), ("Mercury", 14), ("Jupiter", 22), ("Saturn", 27), ("Mars", 30)],
    3: [("Mercury", 6), ("Jupiter", 12), ("Venus", 17), ("Mars", 24), ("Saturn", 30)],
    4: [("Mars", 7), ("Venus", 13), ("Mercury", 19), ("Jupiter", 26), ("Saturn", 30)],
    5: [("Jupiter", 6), ("Venus", 11), ("Saturn", 18), ("Mercury", 24), ("Mars", 30)],
    6: [("Mercury", 7), ("Venus", 17), ("Jupiter", 21), ("Mars", 28), ("Saturn", 30)],
    7: [("Saturn", 6), ("Mercury", 14), ("Jupiter", 21), ("Venus", 28), ("Mars", 30)],
    8: [("Mars", 7), ("Venus", 11), ("Mercury", 19), ("Jupiter", 24), ("Saturn", 30)],
    9: [("Jupiter", 12), ("Venus", 17), ("Mercury", 21), ("Saturn", 26), ("Mars", 30)],
    10: [("Mercury", 7), ("Jupiter", 14), ("Venus", 22), ("Saturn", 26), ("Mars", 30)],
    11: [("Mercury", 7), ("Venus", 13), ("Jupiter", 20), ("Mars", 25), ("Saturn", 30)],
    12: [("Venus", 12), ("Jupiter", 16), ("Mercury", 19), ("Mars", 28), ("Saturn", 30)],
}

# Gender (Class 1 & 2 notes): male / female planets; Mercury & Saturn neutral.
MALE_PLANETS = {"Sun", "Mars", "Jupiter"}
FEMALE_PLANETS = {"Moon", "Venus"}

NATURAL_MALEFICS = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}   # "papi grah"
NATURAL_BENEFICS = {"Jupiter", "Venus", "Mercury", "Moon"}

# Combustion orbs (degrees from the Sun; Parashari). Retrograde Mercury/Venus use the smaller orb.
COMBUST_ORB = {"Moon": 12, "Mars": 17, "Mercury": 14, "Jupiter": 11, "Venus": 10, "Saturn": 15}
COMBUST_ORB_RETRO = {"Mercury": 12, "Venus": 8}

# Speed order, fastest first (Class 4)
SPEED_ORDER = ["Moon", "Mercury", "Venus", "Sun", "Mars", "Jupiter", "Saturn"]

# Deeptansh orbs (Class 2 screenshot)
DEEPTANSH = {"Sun": 15, "Moon": 12, "Mars": 8, "Mercury": 7, "Jupiter": 9, "Venus": 7, "Saturn": 9,
             "Rahu": 5, "Ketu": 5}

HOUSE_TOPICS = {
    1: "self, health and personality", 2: "wealth and family", 3: "courage, siblings and short travel",
    4: "home, property and mother", 5: "children, education and creativity", 6: "health, enemies and debts",
    7: "marriage, partnerships and public dealings", 8: "obstacles, sudden events and longevity",
    9: "fortune, father and long journeys", 10: "career, status and work", 11: "gains, income and friends",
    12: "expenses, losses and foreign lands",
}


# --------------------------------------------------------------------------
def house_of(lagna_sign: int, sign: int) -> int:
    return ((sign - lagna_sign) % 12) + 1


def sign_of_house(lagna_sign: int, house: int) -> int:
    return ((lagna_sign + house - 2) % 12) + 1


def lord_of_house(lagna_sign: int, house: int) -> str:
    return SIGN_LORD[sign_of_house(lagna_sign, house)]


def relation(planet: str, other: str) -> str:
    """'own' | 'friend' | 'enemy' | 'neutral' — planet's view of `other`."""
    if planet == other:
        return "own"
    if other in FRIENDS.get(planet, ()):
        return "friend"
    if other in ENEMIES.get(planet, ()):
        return "enemy"
    return "neutral"


def is_exalted(name: str, sign: int) -> bool:
    return EXALTATION_SIGN.get(name) == sign


def is_debilitated(name: str, sign: int) -> bool:
    return DEBILITATION_SIGN.get(name) == sign


def is_own_sign(name: str, sign: int) -> bool:
    return sign in OWN_SIGNS.get(name, ())


def is_moolatrikona(name: str, sign: int, degree: float) -> bool:
    mt = MOOLATRIKONA.get(name)
    return bool(mt) and mt[0] == sign and mt[1] <= degree < mt[2]


def in_enemy_sign(name: str, sign: int) -> bool:
    lord = SIGN_LORD[sign]
    return name in PLANETS7 and relation(name, lord) == "enemy"


def in_friend_sign(name: str, sign: int) -> bool:
    return name in PLANETS7 and relation(name, SIGN_LORD[sign]) == "friend"


def is_combust(chart, name: str) -> bool:
    if name not in COMBUST_ORB:
        return False
    p, sun = chart.planets[name], chart.planets["Sun"]
    orb = COMBUST_ORB_RETRO.get(name, COMBUST_ORB[name]) if p.retro else COMBUST_ORB[name]
    d = abs(p.longitude - sun.longitude) % 360
    return min(d, 360 - d) <= orb


def is_day_chart(chart) -> bool:
    """Day = Varsh Pravesh between sunrise and sunset (Class 2): the Sun is in
    the half of the ecliptic above the horizon, i.e. from the Descendant to the
    Ascendant through the MC (exact degrees, not whole signs)."""
    sun_lon = chart.planets["Sun"].longitude
    asc_lon = chart.lagna_degree % 360
    return (sun_lon - asc_lon) % 360 >= 180


def dignity_label(chart, name: str) -> str:
    if name not in PLANETS7:
        return ""
    p = chart.planets[name]
    if is_exalted(name, p.sign):
        return "Exalted"
    if is_debilitated(name, p.sign):
        return "Debilitated"
    if is_moolatrikona(name, p.sign, p.degree):
        return "Moolatrikona"
    if is_own_sign(name, p.sign):
        return "Own sign"
    rel = relation(name, SIGN_LORD[p.sign])
    return {"friend": "Friend's sign", "enemy": "Enemy's sign", "neutral": "Neutral sign"}[rel]
