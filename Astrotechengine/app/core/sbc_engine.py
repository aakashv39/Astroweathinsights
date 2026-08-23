"""
SBC Engine — Sarvatobhadra Chakra (27 Nakshatra + Abhijit Vedh System).

Vedh pairing table (NAKSHATRA_VEDH below) is transcribed directly from
"Argha-Martand" (अर्घ-मार्तण्ड), a printed classical source, rather than
derived/guessed. Two source pages were available (covering Rohini through
Revati, 25 of 28 nakshatras' own entries); the remaining 3 (Ashwini, Bharani,
Krittika) were reconstructed by reciprocity — every relation in the source
appears twice (once from each nakshatra's own perspective), and the pairing
rule is:
  - Samukh (front) is MUTUAL: if A's Samukh target is B, B's Samukh target is A.
  - Vam (left) / Dakshin (right) FLIP with perspective: if A's Vam target is
    B, then B's Dakshin target is A (not Vam back).
This reciprocity was cross-checked against all 25 known entries with zero
contradictions, so it's a reliable reconstruction method. It fully recovers
Ashwini's 3 targets, but only 2-of-3 for Bharani and Krittika each — their
remaining field (Bharani's Vam target, Krittika's Dakshin target) isn't
derivable from the two available pages and is left as None until the missing
page (covering Ashwini/Bharani/Krittika's own entries directly) is available.

From the notes document:
  27 Nakshatras + 1 Abhijit = the full Sarvatobhadra Chakra.
  Sun, Moon, Rahu, Ketu -> always 3-direction Vedh (Samukh + Vam + Dakshin).
  Other 5 (Venus, Saturn, Mars, Mercury, Jupiter) -> only 1 Vedh:
    - Retrograde -> Dakshin Vedh (Rahu/Ketu excluded from this, they're
      always in the 3-direction group above).
    - Direct, speed above that planet's "Madhyam Gati" threshold -> Vam Vedh.
    - Direct, speed at/below threshold -> Samukh Vedh.
  Moon/Sun always move direct (margi) -> their Vam vedh carries extra weight.
  Rahu/Ketu always move retrograde (vakri) -> their Dakshin vedh carries
  extra weight.
  Shubh Vedh on Moon -> Mandi. Ashubh Vedh on Moon -> Teji.
  Jupiter/Venus vedh on Moon has historically preceded large (~700-800 pt)
  BankNifty moves -- flagged as a magnitude hint, not a separate rule.
  Agni planets (Sun, Mars, Ketu) doing vedh while sitting in a Jaltarva rashi
  (4/8/12) reverse their vedh's usual effect.
  Vedh is checked on Moon daily (primary, intraday). Sun and Mercury can also
  be checked the same way for a positional (lower-accuracy) read.
"""
from .config import JALTARVA_RASHI
from .swiss_engine import RASHI_NAMES
from .nakshatra_engine import get_nakshatra_pada

# ── 27 Nakshatra names + Abhijit (28) ──
NAKSHATRA_NAMES = {
    1: "Ashwini",       2: "Bharani",       3: "Krittika",
    4: "Rohini",        5: "Mrigashira",    6: "Ardra",
    7: "Punarvasu",     8: "Pushya",        9: "Ashlesha",
    10: "Magha",        11: "P.Phalguni",   12: "U.Phalguni",
    13: "Hasta",        14: "Chitra",       15: "Swati",
    16: "Vishakha",     17: "Anuradha",     18: "Jyeshtha",
    19: "Moola",        20: "P.Ashadha",    21: "U.Ashadha",
    22: "Shravana",     23: "Dhanishtha",   24: "Shatabhisha",
    25: "P.Bhadrapada", 26: "U.Bhadrapada", 27: "Revati",
    28: "Abhijit",
}

# ── Vedh pairing table, transcribed from Argha-Martand (see module docstring) ──
# nakshatra -> {"Samukh": target, "Vam": target, "Dakshin": target}
NAKSHATRA_VEDH = {
    1:  {"Samukh": 11, "Vam": 4,    "Dakshin": 18},
    2:  {"Samukh": 10, "Vam": None, "Dakshin": 17},   # Vam target unknown (missing source page)
    3:  {"Samukh": 22, "Vam": 16,   "Dakshin": None}, # Dakshin target unknown (missing source page)
    4:  {"Samukh": 28, "Vam": 15,   "Dakshin": 1},
    5:  {"Samukh": 21, "Vam": 14,   "Dakshin": 27},
    6:  {"Samukh": 20, "Vam": 13,   "Dakshin": 26},
    7:  {"Samukh": 19, "Vam": 12,   "Dakshin": 25},
    8:  {"Samukh": 18, "Vam": 11,   "Dakshin": 24},
    9:  {"Samukh": 17, "Vam": 10,   "Dakshin": 23},
    10: {"Samukh": 2,  "Vam": 22,   "Dakshin": 9},
    11: {"Samukh": 1,  "Vam": 28,   "Dakshin": 8},
    12: {"Samukh": 27, "Vam": 21,   "Dakshin": 7},
    13: {"Samukh": 26, "Vam": 20,   "Dakshin": 6},
    14: {"Samukh": 25, "Vam": 19,   "Dakshin": 5},
    15: {"Samukh": 24, "Vam": 18,   "Dakshin": 4},
    16: {"Samukh": 23, "Vam": 17,   "Dakshin": 3},
    17: {"Samukh": 9,  "Vam": 2,    "Dakshin": 16},
    18: {"Samukh": 8,  "Vam": 1,    "Dakshin": 15},
    19: {"Samukh": 7,  "Vam": 27,   "Dakshin": 14},
    20: {"Samukh": 6,  "Vam": 26,   "Dakshin": 13},
    21: {"Samukh": 5,  "Vam": 25,   "Dakshin": 12},
    22: {"Samukh": 3,  "Vam": 23,   "Dakshin": 10},
    23: {"Samukh": 16, "Vam": 9,    "Dakshin": 22},
    24: {"Samukh": 15, "Vam": 8,    "Dakshin": 28},
    25: {"Samukh": 14, "Vam": 7,    "Dakshin": 21},
    26: {"Samukh": 13, "Vam": 6,    "Dakshin": 20},
    27: {"Samukh": 12, "Vam": 5,    "Dakshin": 19},
    28: {"Samukh": 4,  "Vam": 24,   "Dakshin": 11},
}

# Abhijit's classical span: the last pada of Uttara Ashadha (276°40') through
# the first pada of Shravana (283°20'), the most commonly cited boundary.
# Scoped to SBC only (not the shared nakshatra_engine.py used everywhere
# else) so this doesn't change nakshatra results for any other engine.
_ABHIJIT_START = 276 + 40 / 60
_ABHIJIT_END = 283 + 20 / 60


def sbc_nakshatra(longitude: float) -> int:
    """Nakshatra number (1-27, or 28 for Abhijit) for a sidereal longitude."""
    longitude = longitude % 360
    if _ABHIJIT_START <= longitude < _ABHIJIT_END:
        return 28
    return int(longitude / (360 / 27)) + 1


# ── SBC quadrant grouping (Abhijit sits with the North group it's carved
# out of, between U.Ashadha and Shravana) ──
SBC_SIDES = {
    "East":  [1, 2, 3, 4, 5, 6],
    "South": [7, 8, 9, 10, 11, 12, 13],
    "West":  [14, 15, 16, 17, 18, 19, 20],
    "North": [21, 22, 23, 24, 25, 26, 27, 28],
}


def get_sbc_side(nak: int) -> str:
    for side, naks in SBC_SIDES.items():
        if nak in naks:
            return side
    return "Unknown"


# ── Planets that give 3-direction vedh ──
THREE_DIR_PLANETS = {"sun", "moon", "rahu", "ketu"}

# ── Classification ──
BENEFIC = {"venus", "jupiter", "neptune"}
MALEFIC = {"saturn", "mars", "rahu", "ketu", "pluto", "uranus"}

# "Madhyam Gati" (medium/mean speed) threshold per planet, in degrees/day —
# the boundary between Samukh vedh (speed at/below this) and Vam vedh (speed
# above this) for the 5 single-vedh planets. The speed sheet gives these as
# arcminutes'arcseconds" (not degrees'minutes") — confirmed empirically: read
# as arcminutes, Mars/Jupiter/Saturn's values (0.524/0.083/0.033 deg/day)
# match their real astronomical mean daily motion almost exactly, which is
# exactly what "Madhyam" (average) Gati should be. Read as whole degrees
# instead, every threshold would be far higher than any planet's actual
# fastest possible motion and this rule would never fire for any planet.
SPEED_MADHYAM_GATI = {
    "mars": (31 + 26 / 60) / 60,
    "mercury": (59 + 8 / 60) / 60,
    "jupiter": (5 + 0 / 60) / 60,
    "venus": (59 + 8 / 60) / 60,
    "saturn": (2 + 0 / 60) / 60,
}

# Positions where a Jupiter/Venus vedh has historically preceded a large
# (~700-800 point) BankNifty move — a magnitude hint, not a direction rule
# (direction is already decided by Shubh/Ashubh classification).
BIG_MOVE_VEDH_PLANETS = {"jupiter", "venus"}

AGNI_VEDH_PLANETS = {"sun", "mars", "ketu"}


def get_nakshatra_name(nak: int) -> str:
    return NAKSHATRA_NAMES.get(nak, f"Nak-{nak}")


def get_vedh_targets(source_nak: int, planet: str, retrograde: bool = False,
                      speed: float = None) -> list:
    """
    Returns list of vedh targets from a source nakshatra.

    Sun/Moon/Rahu/Ketu -> all 3 directions (Samukh + Vam + Dakshin).
    Other planets, retrograde -> Dakshin vedh only.
    Other planets, direct, speed above that planet's Madhyam Gati threshold
      -> Vam vedh only.
    Other planets, direct, speed at/below threshold (or speed unknown)
      -> Samukh vedh only.
    """
    pairs = NAKSHATRA_VEDH.get(source_nak)
    if not pairs:
        return []

    targets = []

    def _add(direction):
        target = pairs.get(direction)
        if target is not None:
            targets.append({"target": target, "direction": direction})

    if planet in THREE_DIR_PLANETS:
        _add("Samukh")
        _add("Vam")
        _add("Dakshin")
    elif retrograde:
        target = pairs.get("Dakshin")
        if target is not None:
            targets.append({"target": target, "direction": "Dakshin (Retro)"})
    else:
        threshold = SPEED_MADHYAM_GATI.get(planet)
        if threshold is not None and speed is not None and abs(speed) > threshold:
            target = pairs.get("Vam")
            if target is not None:
                targets.append({"target": target, "direction": "Vam (fast)"})
        else:
            target = pairs.get("Samukh")
            if target is not None:
                targets.append({"target": target, "direction": "Samukh"})

    return targets


def classify_vedh(planet: str) -> str:
    """Returns 'Shubh', 'Ashubh', or 'Neutral'."""
    if planet in BENEFIC:
        return "Shubh"
    elif planet in MALEFIC:
        return "Ashubh"
    return "Neutral"


def vedh_effect(vedh_type: str) -> str:
    """
    From the notes:
      Shubh Vedh on Moon -> Mandi
      Ashubh Vedh on Moon -> Teji
    """
    if vedh_type == "Shubh":
        return "Mandi"
    elif vedh_type == "Ashubh":
        return "Teji"
    return "Neutral"


def is_agni_reversed(planet: str, rashi) -> bool:
    """
    From the notes: Agni planets (Sun, Mars, Ketu) doing vedh while sitting in
    a Jaltarva rashi (4/8/12) reverse their vedh's usual effect.
    """
    return planet in AGNI_VEDH_PLANETS and rashi in JALTARVA_RASHI


def _vedh_on_target(planets: dict, target_planet: str) -> tuple:
    """
    Computes every vedh landing on target_planet's nakshatra (e.g. Moon for
    the primary daily/intraday read, or Sun/Mercury for a positional read).
    Returns (vedh_list, score).
    """
    if target_planet not in planets:
        return [], 0

    target_nak = sbc_nakshatra(planets[target_planet]["degree"])
    vedh_list = []
    score = 0

    for planet, data in planets.items():
        if planet == target_planet:
            continue
        p_nak = sbc_nakshatra(data["degree"])
        retro = data.get("retrograde", False)
        speed = data.get("speed")
        targets = get_vedh_targets(p_nak, planet, retro, speed)

        for t in targets:
            if t["target"] != target_nak:
                continue
            vedh_type = classify_vedh(planet)
            effect = vedh_effect(vedh_type)
            reversed_by_agni = is_agni_reversed(planet, data.get("rashi"))
            entry = {
                "source_planet": planet,
                "source_nakshatra": p_nak,
                "source_nakshatra_name": get_nakshatra_name(p_nak),
                "target_nakshatra": t["target"],
                "target_nakshatra_name": get_nakshatra_name(t["target"]),
                "direction": t["direction"],
                "vedh_type": vedh_type,
                "retrograde": retro,
            }
            if reversed_by_agni and effect != "Neutral":
                effect = "Teji" if effect == "Mandi" else "Mandi"
                entry["reversed_by"] = "Agni planet in Jaltarva rashi"
            entry["effect"] = effect
            if planet in BIG_MOVE_VEDH_PLANETS:
                entry["magnitude_hint"] = "Historically ~700-800 point BankNifty move"
            vedh_list.append(entry)

            if effect == "Mandi":
                score -= 3
            elif effect == "Teji":
                score += 3

    return vedh_list, score


def calculate_sbc(planets: dict) -> dict:
    """
    Full SBC Vedh calculation.

    planets: dict with planet name -> {
        'degree': float,
        'retrograde': bool,
        'speed': float (optional, needed for the 5 single-vedh planets'
                 Samukh/Vam selection),
        'rashi': int (optional, needed for the Agni-in-Jaltarva reversal),
    }

    Returns:
    - Moon vedh (primary, daily/intraday) + sbc_score (used by the master
      scoring engine)
    - Sun and Mercury vedh (secondary, positional — lower accuracy per the
      notes, not folded into sbc_score)
    - All vedh produced by every planet
    """
    if "moon" not in planets:
        return {"error": "Moon data required for SBC"}

    moon_nak = sbc_nakshatra(planets["moon"]["degree"])
    moon_vedh, sbc_score = _vedh_on_target(planets, "moon")
    sun_vedh, sun_vedh_score = _vedh_on_target(planets, "sun")
    mercury_vedh, mercury_vedh_score = _vedh_on_target(planets, "mercury")

    all_vedh = []
    for planet, data in planets.items():
        p_nak = sbc_nakshatra(data["degree"])
        retro = data.get("retrograde", False)
        speed = data.get("speed")
        for t in get_vedh_targets(p_nak, planet, retro, speed):
            all_vedh.append({
                "source_planet": planet,
                "source_nakshatra": p_nak,
                "source_nakshatra_name": get_nakshatra_name(p_nak),
                "target_nakshatra": t["target"],
                "target_nakshatra_name": get_nakshatra_name(t["target"]),
                "direction": t["direction"],
                "vedh_type": classify_vedh(planet),
                "retrograde": retro,
            })

    return {
        "moon_nakshatra": moon_nak,
        "moon_nakshatra_name": get_nakshatra_name(moon_nak),
        "moon_side": get_sbc_side(moon_nak),
        "sbc_score": sbc_score,
        "moon_vedh_count": len(moon_vedh),
        "moon_vedh": moon_vedh,
        "sun_vedh_score": sun_vedh_score,
        "sun_vedh": sun_vedh,
        "mercury_vedh_score": mercury_vedh_score,
        "mercury_vedh": mercury_vedh,
        "total_vedh_count": len(all_vedh),
        "all_vedh": all_vedh,
    }


def _motion_state(planet: str, retrograde: bool, speed) -> str:
    if planet in THREE_DIR_PLANETS:
        return "Retrograde" if retrograde else "Direct (3-dir)"
    if retrograde:
        return "Retrograde"
    threshold = SPEED_MADHYAM_GATI.get(planet)
    if threshold is not None and speed is not None and abs(speed) > threshold:
        return "Fast (Vam)"
    return "Normal (Samukh)"


def build_sbc_grid(planets: dict) -> dict:
    """
    Planet-as-column SBC grid: for each planet, its position, motion state,
    and the vedh it produces in each direction — the layout reference
    software (e.g. Jagannath Hora) uses, rebuilt with the fields we can
    actually compute correctly (position/speed/vedh). Fields that software
    also shows but we don't have a verified formula for (Nakshatramsha,
    Adyakshar, Latta, pada-level sub-vedh) are intentionally left out rather
    than guessed.
    """
    if "moon" not in planets:
        return {"error": "Moon data required for SBC"}

    moon_nak = sbc_nakshatra(planets["moon"]["degree"])

    # nakshatra -> [planets currently there], for the "planets there" cross-ref
    occupants = {}
    for planet, data in planets.items():
        nak = sbc_nakshatra(data["degree"])
        occupants.setdefault(nak, []).append(planet)

    def _target_label(nak):
        occ = [p for p in occupants.get(nak, [])]
        names = get_nakshatra_name(nak)
        if occ:
            names += " (" + ", ".join(o.capitalize() for o in occ) + ")"
        return names

    grid = {}
    for planet, data in planets.items():
        degree = data["degree"]
        nak = sbc_nakshatra(degree)
        rashi = data.get("rashi")
        retro = data.get("retrograde", False)
        speed = data.get("speed")
        targets = get_vedh_targets(nak, planet, retro, speed)

        vedh_by_dir = {"Samukh": None, "Vam": None, "Dakshin": None}
        for t in targets:
            base_dir = t["direction"].split(" ")[0]
            vedh_by_dir[base_dir] = _target_label(t["target"])

        hits_moon = any(t["target"] == moon_nak for t in targets)
        vedh_type = classify_vedh(planet)
        moon_effect = None
        if hits_moon:
            moon_effect = vedh_effect(vedh_type)
            if is_agni_reversed(planet, rashi) and moon_effect != "Neutral":
                moon_effect = "Teji" if moon_effect == "Mandi" else "Mandi"

        deg_in_rashi = degree % 30
        deg_int = int(deg_in_rashi)
        min_part = (deg_in_rashi - deg_int) * 60

        grid[planet] = {
            "Degree": f"{deg_int}°{min_part:04.1f}'",
            "Sign": RASHI_NAMES.get(rashi, ""),
            "Nakshatra": get_nakshatra_name(nak),
            "Pada": get_nakshatra_pada(degree) if nak != 28 else "—",
            "Speed": round(speed, 4) if speed is not None else None,
            "Motion": _motion_state(planet, retro, speed),
            "Samukh Vedh": vedh_by_dir["Samukh"] or "—",
            "Vam Vedh": vedh_by_dir["Vam"] or "—",
            "Dakshin Vedh": vedh_by_dir["Dakshin"] or "—",
            "Vedh Type": vedh_type,
            "Hits Moon": moon_effect if hits_moon else "No",
        }

    return {"moon_nakshatra_name": get_nakshatra_name(moon_nak), "planets": grid}
