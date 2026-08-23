"""
Budh (Mercury) Special Engine — Most important for BankNifty.
From "My Notes (2).docx":
  1. Budh retrograde + combust with BENEFIC influence nearby -> Teji;
     with MALEFIC influence nearby -> Mandi (direction depends on which:
     "Bakriya, asth aur subh prabhav mein ho to aachi teji karega, aur
     ashubh prabhav mein mandi kar dega").
  2. Budh direct (margi) -> Mandi.
  3. Budh with Guru/Shukra/Neptune (conjunct) -> Teji.
  4. Budh neech (debilitated, Pisces/12) -> reverses the Asth/Sun-0deg case.
  5. Budh 0 deg with Sun (asth/combust) -> Mandi by default, but flips to
     Teji if Mercury is in its debilitated sign at the time (matches the
     notes' 2022-04-04 example: Budh in Meen/Pisces -> result ulta).
  6. Asth effect starts 2 days before exact combustion -- not modeled here,
     would need a forward-looking ephemeris lookahead.
"""
from .combust_engine import is_combust
from .config import BENEFIC_PLANETS, MALEFIC_PLANETS, DEBILITATION

CONJUNCTION_ORB = 5  # degrees


def _nearby_influence(planets: dict, mercury_deg: float) -> str:
    """Returns 'benefic', 'malefic', or None depending on which kind of
    planet is within CONJUNCTION_ORB of Mercury (excluding Sun/Mercury)."""
    benefic_near = False
    malefic_near = False
    for p, data in planets.items():
        if p in ("mercury", "sun"):
            continue
        diff = abs(data["degree"] - mercury_deg)
        diff = min(diff, 360 - diff)
        if diff >= CONJUNCTION_ORB:
            continue
        if p in BENEFIC_PLANETS:
            benefic_near = True
        elif p in MALEFIC_PLANETS:
            malefic_near = True
    if benefic_near and not malefic_near:
        return "benefic"
    if malefic_near and not benefic_near:
        return "malefic"
    return None


def evaluate_budh(planets: dict) -> dict:
    """
    Evaluates Mercury special logic.
    planets: dict with at least 'mercury', 'sun' entries (plus whichever
    other planets are available, used for the nearby-influence check).
    Each entry must have 'degree', 'retrograde'; 'mercury' should also
    include 'rashi' if available (used for the debilitation-reversal case).
    Returns dict with 'score', 'details', 'combust', 'debilitated'.
    """
    mercury = planets["mercury"]
    sun = planets["sun"]
    score = 0
    details = []

    combust = is_combust("mercury", mercury["degree"], sun["degree"])
    mercury_rashi = mercury.get("rashi")
    debilitated = mercury_rashi is not None and mercury_rashi == DEBILITATION.get("mercury")

    # Rule 1: Retro + Combust -> direction depends on nearby benefic/malefic influence
    if mercury["retrograde"] and combust:
        influence = _nearby_influence(planets, mercury["degree"])
        if influence == "malefic":
            score -= 4
            details.append("Budh Bakri+Asth with malefic influence → Mandi")
        else:
            score += 4
            details.append("Budh Bakri+Asth → Strong Teji")

    # Rule 2: Margi → Mandi
    if not mercury["retrograde"]:
        score -= 2
        details.append("Budh Margi → Mandi")

    # Rule 3: Conjunction with Jupiter, Venus, or Neptune → Teji
    for p in ["jupiter", "venus", "neptune"]:
        if p not in planets:
            continue
        diff = abs(planets[p]["degree"] - mercury["degree"])
        diff = min(diff, 360 - diff)
        if diff < CONJUNCTION_ORB:
            score += 2
            details.append(f"Budh conjunct {p.title()} → Teji")

    # Rule 5: 0° with Sun (Asth) → Mandi by default, Teji if Mercury debilitated
    sun_diff = abs(mercury["degree"] - sun["degree"])
    sun_diff = min(sun_diff, 360 - sun_diff)
    if sun_diff < 1:
        if debilitated:
            score += 3
            details.append("Budh 0° with Sun, Debilitated (neech) → reversed → Teji")
        else:
            score -= 3
            details.append("Budh 0° with Sun (Asth) → Mandi")

    return {"score": score, "details": details, "combust": combust, "debilitated": debilitated}
