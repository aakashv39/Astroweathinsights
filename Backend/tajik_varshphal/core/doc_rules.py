"""
Annual readings taken from "Tajik VarshPhal_final.docx" — Class 7 (Moon),
Class 9 (Muntha, Munthesh, Varshesh, case-study checklist) and Class 10
(important indications). Every finding carries the class it comes from.

Not covered here (need data this engine does not compute): transit rules,
MD/AD (Vimshottari / Mudda dasha) rules, Ashtakavarga, Tri-pati Adi Chakra.

Finding: {topic, tone: positive|caution|negative|info, title, text, basis}
"""

from __future__ import annotations

from tajik_varshphal.core.aspects import FRIENDLY, aspects_sign, category, connected, tajik_aspect
from tajik_varshphal.core.dignity import (
    DEEPTANSH, NATURAL_BENEFICS, NATURAL_MALEFICS, PLANETS7, SIGN_LORD, SIGN_NAMES, dignity_label, house_of,
    is_combust, is_debilitated, sign_of_house,
)
from tajik_varshphal.core.yogas import is_strong, is_weak, ishraf, itthasala

MUNTHESH_READING = {
    1: "a good placement for the Munthesh.",
    2: "wealth gain and support in family matters — all things of the 2nd house prosper.",
    3: "victory over enemies, courage, honour and respect, gains through brothers and neighbours; "
       "intuition gives correct results.",
    4: "health issues (including respiratory trouble), problems from enemies, lack of mental peace, "
       "problems in family life, at the job and from the government.",
    5: "happiness from children, creativity, benefit from the government; good for education.",
    6: "very inauspicious — disease, a restless mind, needless enmity, rising expenses, losses, theft, loans.",
    7: "unfavourable — damage to public image, hardship for the spouse, business loss, problems with partners.",
    8: "a constant undercurrent of fear, unprecedented problems, loss of faith, bad company, trouble for "
       "in-laws and family; sea voyages.",
    9: "the best results — luck, wishes fulfilled, growth and prosperity.",
    10: "work undertaken gets completed; growth, rise in status and help from the government.",
    11: "gains and support from friends, government and business; comforts and wishes fulfilled.",
    12: "expenses rise beyond understanding — isolation, hospitalisation, change of place, losses.",
}

MOON_CONTACT = {
    "Sun": "disrepute, failure, fever, irritability, eye trouble, low confidence",
    "Mars": "fear of enemies or weapons, pain, surgery, accident, violence",
    "Mercury": "gain of knowledge, good learning and a wider circle of friends",
    "Jupiter": "wisdom, religious and spiritual inclination, rising wealth, childbirth, children's success",
    "Venus": "luxury, vehicles and comforts",
    "Saturn": "health issues, losses, depression, colds, mental tension",
    "Rahu": "fear, deception, sudden accidents",
    "Ketu": "instability, irritation, feeling alone, restlessness, lack of results, sorrow, health issues",
}

HOUSE_PEOPLE = {2: "family", 3: "siblings and neighbours", 4: "mother and home", 5: "children",
                6: "maternal relatives and subordinates", 7: "spouse and partners", 8: "in-laws",
                9: "father and teachers", 10: "employer and seniors", 11: "friends and elder siblings",
                12: "people abroad / distant places"}

TITHI_NAMES = ["Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami", "Ashtami",
               "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAY_LORD = {"Sunday": "Sun", "Monday": "Moon", "Tuesday": "Mars", "Wednesday": "Mercury",
                "Thursday": "Jupiter", "Friday": "Venus", "Saturday": "Saturn"}
NAKSHATRAS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
              "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
              "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
              "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]


def nakshatra(lon: float) -> str:
    return NAKSHATRAS[int((lon % 360) / (360 / 27))]


class Ctx:
    def __init__(self, varsh, natal, bala, harsha, varshesh, muntha_sign, munthesh, sahams, yogas, day):
        self.v, self.n = varsh, natal
        self.bala, self.harsha = bala, harsha
        self.varshesh, self.muntha_sign, self.munthesh = varshesh, muntha_sign, munthesh
        self.sahams, self.yogas, self.day = sahams, yogas, day
        self.L = SIGN_LORD[varsh.lagna_sign]                       # VF Lagnesh

    def h(self, planet):                       # house in the Varsh chart
        return house_of(self.v.lagna_sign, self.v.planets[planet].sign)

    def lord(self, house):                     # lord of a Varsh house
        return SIGN_LORD[sign_of_house(self.v.lagna_sign, house)]

    def nh(self, planet):                      # house in the natal chart
        return house_of(self.n.lagna_sign, self.n.planets[planet].sign)

    def nlord(self, house):
        return SIGN_LORD[sign_of_house(self.n.lagna_sign, house)]

    def in_house(self, house):
        return [p for p in self.v.planets if self.h(p) == house]

    def influence(self, house, group):
        """Planets of `group` occupying or Tajik-aspecting a Varsh house."""
        s = sign_of_house(self.v.lagna_sign, house)
        return [p for p in group if aspects_sign(self.v, p, s)]

    def sign_influence(self, sign, group):
        return [p for p in group if aspects_sign(self.v, p, sign)]

    def strong(self, p):
        return is_strong(self.v, self.bala, p)

    def weak(self, p):
        return is_weak(self.v, self.bala, p)

    def malefic_link(self, p):
        return [m for m in NATURAL_MALEFICS if m != p and connected(self.v, p, m)]

    def point_link(self, planet, lon):
        """Planet occupies or Tajik-aspects a saham point within half its deeptansh."""
        if planet not in PLANETS7:
            return False
        p = self.v.planets[planet]
        cat = category(p.sign, int((lon % 360) // 30) + 1)
        return cat is not None and abs(p.degree - lon % 30) <= DEEPTANSH[planet] / 2


def _f(topic, tone, title, text, basis):
    return {"topic": topic, "tone": tone, "title": title, "text": text, "basis": basis}


def evaluate(c: Ctx) -> list[dict]:
    F: list[dict] = []
    v, L = c.v, c.L
    muntha_house = house_of(v.lagna_sign, c.muntha_sign)
    mh_house = c.h(c.munthesh)

    # ── Muntha / Munthesh / Varshesh (Class 9) ─────────────────────────────
    if muntha_house in (9, 10, 11):
        F.append(_f("Muntha", "positive", f"Muntha in house {muntha_house}",
                    "Muntha in the 9th, 10th or 11th house makes it a very good year.", "Class 9"))
    elif muntha_house in (4, 6, 8, 12):
        F.append(_f("Muntha", "negative", f"Muntha in house {muntha_house}",
                    f"Muntha in the 4th, 6th, 8th or 12th house is unfavourable. Remedy from the notes: "
                    f"charity (daan) of the Munthesh, {c.munthesh}.", "Class 9"))
    elif muntha_house in (1, 2, 3, 5):
        extra = (" In the Varsh Lagna it is good for health, material work, status and fortune."
                 if muntha_house == 1 else "")
        F.append(_f("Muntha", "positive", f"Muntha in house {muntha_house}",
                    "Muntha in the 1st, 2nd, 3rd or 5th house gives results between normal and good." + extra, "Class 9"))
    else:
        F.append(_f("Muntha", "info", f"Muntha in house {muntha_house}",
                    "The notes give no separate verdict for Muntha in the 7th house; read it with the Munthesh.", "Class 9"))

    good = mh_house in (1, 2, 3, 5, 9, 10, 11)
    F.append(_f("Munthesh", "positive" if good else "negative", f"Munthesh {c.munthesh} in house {mh_house}",
                f"Munthesh in house {mh_house}: {MUNTHESH_READING[mh_house]}"
                + ("" if good else f" Muntha/Munthesh being unfavourable, the notes advise charity (daan) of "
                                   f"{c.munthesh} to avoid hardship."), "Class 9"))

    vb = c.bala[c.varshesh]["VB"]
    grade, tone = (("fully strong", "positive") if vb >= 12 else ("medium strong", "info") if vb >= 6
                   else ("weak", "caution"))
    F.append(_f("Varshesh", tone, f"Varshesh {c.varshesh} is {grade}",
                f"The Varshesh is the third Lagna of the year and should be strong. {c.varshesh} has Viswa Bala "
                f"{vb:.2f} — {grade} (12+ fully strong, 6–12 medium, below 6 weak). It sits in house {c.h(c.varshesh)}.",
                "Class 9"))
    linked = sorted({p for p in PLANETS7 + ["Rahu", "Ketu"]
                     if p not in (c.varshesh, c.munthesh)
                     and (connected(v, p, c.varshesh) or connected(v, p, c.munthesh))})
    vm = (c.varshesh == c.munthesh) or connected(v, c.varshesh, c.munthesh)
    F.append(_f("Varshesh", "info", "Prominent planets this year",
                ("Varshesh and Munthesh are " + ("the same planet" if c.varshesh == c.munthesh else
                                                  "connected" if vm else "not directly connected") + ". ")
                + ("Planets connected with them become prominent this year: " + ", ".join(linked) + "."
                   if linked else "No other planet is connected with them."), "Class 9"))

    # ── Case-study checklist (Class 9) ─────────────────────────────────────
    natal_rising = house_of(c.n.lagna_sign, v.lagna_sign)
    F.append(_f("Year checks", "negative" if natal_rising == 8 else "info",
                f"Natal {natal_rising}{_sfx(natal_rising)} house rises",
                f"The Varsh Lagna ({SIGN_NAMES[v.lagna_sign]}) is the sign of your natal house {natal_rising}."
                + (" A rising natal 8th house is unfavourable." if natal_rising == 8 else ""), "Class 9"))
    dust = [f"{c.nlord(h)} (natal {h}{_sfx(h)} lord) in house {c.h(c.nlord(h))}" for h in (6, 8, 12)]
    F.append(_f("Year checks", "info", "Natal 6th, 8th and 12th lords",
                "; ".join(dust) + "." + (" A good Muntha keeps these problems under control."
                                         if muntha_house in (1, 2, 3, 5, 9, 10, 11) else ""), "Class 9"))
    nl = c.nlord(1)
    F.append(_f("Year checks", "info", f"Natal Lagnesh {nl}",
                f"Natal Lagnesh {nl} is in Varsh house {c.h(nl)} ({dignity_label(v, nl) or 'node'}).", "Class 9"))
    with_l = [p for p in v.planets if p != L and v.planets[p].sign == v.planets[L].sign]
    F.append(_f("Year checks", "info", f"Varsh Lagnesh {L}",
                f"Varsh Lagnesh {L} is in house {c.h(L)} ({dignity_label(v, L)})"
                + (f", together with {', '.join(with_l)}." if with_l else ", alone."), "Class 9"))

    if v.lagna_sign == c.n.lagna_sign:
        same_nak = nakshatra(v.planets["Moon"].longitude) == nakshatra(c.n.planets["Moon"].longitude)
        F.append(_f("Year checks", "negative", "Dui Janma",
                    "The natal Lagna rises again as the Varsh Lagna (Dui Janma) — a year of hardship."
                    + (" The birth nakshatra is also repeated, which makes it very severe." if same_nak else ""), "Class 9"))

    t = int(((v.planets["Moon"].longitude - v.planets["Sun"].longitude) % 360) // 12) + 1
    paksha = "Shukla" if t <= 15 else "Krishna"
    tn = t if t <= 15 else t - 15
    name = "Amavasya" if t == 30 else TITHI_NAMES[tn - 1]
    bad_tithi = tn in (4, 9, 12, 14) or t == 30 or t == 1
    F.append(_f("Year checks", "caution" if bad_tithi else "info", f"Tithi at Varsh Pravesh: {paksha} {name}",
                f"The Varsh Pravesh falls on {paksha} {name}."
                + (" Chaturthi, Navami, Dwadashi, Chaturdashi, Amavasya and Shukla Pratipada indicate problems."
                   if bad_tithi else " Not one of the tithis the notes flag as problematic."), "Class 9"))

    sr = v.solar_return_datetime
    if sr is not None:
        idx = sr.weekday()
        if not c.day and sr.hour < 12:              # before sunrise: Vedic day is the previous day
            idx = (idx - 1) % 7
        wd = WEEKDAYS[idx]
        lord = WEEKDAY_LORD[wd]
        malefic_day = lord in ("Sun", "Mars", "Saturn")
        F.append(_f("Year checks", "caution" if malefic_day else "info", f"Varsh Pravesh on a {wd}",
                    f"The year begins on {wd}, ruled by {lord}."
                    + (" A Varsh Pravesh on a natural malefic's day brings stress." if malefic_day else ""), "Class 9"))

    # ── Moon (Class 7) ─────────────────────────────────────────────────────
    moon_bad = c.weak("Moon") or c.malefic_link("Moon") or c.h("Moon") in (6, 8, 12)
    malefic_in_lagna = any(c.h(m) == 1 for m in NATURAL_MALEFICS)
    lagna_bad = malefic_in_lagna or c.weak(L) or c.h(L) in (6, 8, 12)
    if moon_bad and lagna_bad:
        F.append(_f("Moon", "negative", "Moon and Lagna both afflicted",
                    "Both the Moon and the Lagna (or its lord) are afflicted — the notes read this as a year that "
                    "does not go well overall.", "Class 7"))
    for p, effect in MOON_CONTACT.items():
        if connected(v, "Moon", p):
            tone = "positive" if p in ("Mercury", "Jupiter", "Venus") else "caution"
            F.append(_f("Moon", tone, f"Moon connected with {p}", f"Moon–{p} contact this year: {effect}.", "Class 7"))

    # ── Class 10: important indications ────────────────────────────────────
    l8, l2, l4, l5, l6, l7, l9, l10, l12 = (c.lord(h) for h in (8, 2, 4, 5, 6, 7, 9, 10, 12))
    roga = c.sahams.get("Roga", {}).get("longitude")
    putra = c.sahams.get("Putra", {}).get("longitude")

    # Health
    natal8_rises = sign_of_house(c.n.lagna_sign, 8) == v.lagna_sign
    if c.h(L) == 8 or c.h(l8) == 1 or natal8_rises:
        cut = [x for x in ("Ketu", "Mars") if x != L and connected(v, L, x)]
        F.append(_f("Health", "caution", "Health indication",
                    "Lagnesh in the 8th, the 8th lord in the Lagna, or the natal 8th sign rising points to health "
                    "problems." + (f" With {' and '.join(cut)} connected, an operation or injury is possible." if cut else ""),
                    "Class 10"))
    if c.h("Sun") in (6, 8, 12) and c.h("Moon") in (6, 8, 12):
        F.append(_f("Health", "negative", "Sun and Moon in dusthana", "Sun and Moon both in 6/8/12 — a painful, troublesome year.", "Class 10"))
    trio = {c.h(c.nlord(1)), c.h(L), c.h(c.munthesh)}
    if len(trio) == 1:
        hh = trio.pop()
        if hh in (4, 6, 8, 12) and aspects_sign(v, "Saturn", sign_of_house(v.lagna_sign, hh)):
            F.append(_f("Health", "negative", "Lagneshes and Munthesh together under Saturn",
                        f"Natal Lagnesh, Varsh Lagnesh and Munthesh are together in house {hh} under Saturn's "
                        f"influence — a year to take great care of health.", "Class 10"))
    if is_combust(v, l8) and (v.planets[l8].sign in (v.planets[L].sign, v.planets[c.munthesh].sign)) and l8 not in (L, c.munthesh):
        F.append(_f("Health", "caution", "Combust 8th lord with Lagnesh/Munthesh",
                    f"The 8th lord {l8} is combust and sits with the Lagnesh or Munthesh — indicates health problems.", "Class 10"))
    if roga is not None:
        hit = [p for p in {L, c.munthesh, c.varshesh} if c.point_link(p, roga)]
        if hit:
            F.append(_f("Health", "caution", "Link with Roga Saham",
                        f"{', '.join(sorted(hit))} {'is' if len(hit) == 1 else 'are'} connected with the Roga Saham — health problems are indicated.", "Class 10"))
    mal8 = [m for m in NATURAL_MALEFICS if c.h(m) == 8]
    if c.h("Moon") == 1 and mal8 and [m for m in NATURAL_MALEFICS if m not in mal8 and aspects_sign(v, m, sign_of_house(v.lagna_sign, 8))]:
        F.append(_f("Health", "caution", "Moon in Lagna, afflicted 8th",
                    "Moon in the Lagna with a malefic in the 8th that is aspected by another malefic — unfavourable for health.", "Class 10"))

    # Wealth
    if c.varshesh == "Jupiter" and c.bala["Jupiter"]["VB"] > 10:
        nj2 = c.nh("Jupiter") == 2 or aspects_sign(c.n, "Jupiter", sign_of_house(c.n.lagna_sign, 2)) or connected(c.n, "Jupiter", c.nlord(2))
        if nj2:
            F.append(_f("Wealth", "positive", "Strong Jupiter as Varshesh", "Jupiter is a fully strong Varshesh and linked to the natal 2nd house — a year of much money.", "Class 10"))
    if c.nh("Mercury") == 6 and c.h("Mercury") == 2:
        F.append(_f("Wealth", "positive", "Mercury from natal 6th to Varsh 2nd", "Mercury in the natal 6th and the Varsh 2nd gives a lot of money.", "Class 10"))
    if c.varshesh == "Venus" and c.bala["Venus"]["VB"] > 10 and c.h("Venus") == 2 and connected(v, "Venus", "Mercury"):
        F.append(_f("Wealth", "positive", "Strong Venus Varshesh in 2nd", "A strong Venus as Varshesh in the 2nd, connected with Mercury, gives a lot of money.", "Class 10"))
    mal2 = [m for m in NATURAL_MALEFICS if c.h(m) == 2]
    debil2 = [p for p in c.in_house(2) if p in PLANETS7 and is_debilitated(p, v.planets[p].sign)]
    if mal2 and (c.weak(l2) or debil2):
        F.append(_f("Wealth", "negative", "Afflicted 2nd house", "A malefic in the 2nd with a weak 2nd lord (or a debilitated planet there) — a poor year for money.", "Class 10"))
    if c.varshesh == "Jupiter" and c.h("Jupiter") == 8 and c.malefic_link("Jupiter"):
        F.append(_f("Wealth", "negative", "Jupiter Varshesh in 8th with malefics", "Jupiter as Varshesh in the 8th with a malefic connection — money loss is indicated.", "Class 10"))
    if c.h(l8) == 2 and c.weak(L):
        F.append(_f("Wealth", "negative", "8th lord in 2nd, weak Lagnesh", f"The 8th lord {l8} in the 2nd with a weak Lagnesh — money loss.", "Class 10"))

    # Relationships (Ishraf with any house lord)
    for hh in range(2, 13):
        k = c.lord(hh)
        if k != L and hh != 10 and ishraf(v, L, k):
            F.append(_f("Relationships", "caution", f"Ishraf: Lagnesh and {hh}{_sfx(hh)} lord",
                        f"Lagnesh {L} separates (Ishraf) from {k}, lord of house {hh} — distance from {HOUSE_PEOPLE[hh]}.", "Class 10"))

    # Property
    if L != l4 and itthasala(v, L, l4):
        F.append(_f("Property", "positive", "Lagnesh–4th lord Itthasala", "Itthasala between the Varsh Lagnesh and the 4th lord — property will be gained.", "Class 10"))

    # Children
    if c.bala[c.varshesh]["VB"] > 10 and c.h(c.varshesh) == 5 and putra is not None and c.point_link(c.varshesh, putra):
        F.append(_f("Children", "positive", "Strong Varshesh in 5th with Putra Saham", "A strong Varshesh in the 5th connected with the Putra Saham — childbirth is indicated.", "Class 10"))
    if c.strong("Jupiter") and (c.h("Jupiter") == 5 or c.varshesh == "Jupiter"):
        F.append(_f("Children", "positive", "Strong Jupiter", "A strong Jupiter in the 5th or as Varshesh raises the probability of childbirth.", "Class 10"))
    if any(k != L and itthasala(v, L, k) for k in {l5, "Jupiter"}):
        F.append(_f("Children", "positive", "Lagnesh linked to the 5th", "Itthasala between the Lagnesh and the 5th lord / Jupiter (karaka) — childbirth is indicated.", "Class 10"))
    if muntha_house == 5 and c.strong(c.munthesh) and mh_house in (1, 2, 3, 5, 9, 10, 11) and aspects_sign(v, c.munthesh, c.muntha_sign):
        F.append(_f("Children", "positive", "Muntha in 5th, strong Munthesh", "Muntha in the 5th, with a strong Munthesh in a good house aspecting it — childbirth.", "Class 10"))
    if sign_of_house(c.n.lagna_sign, 5) == v.lagna_sign and c.influence(5, NATURAL_BENEFICS):
        F.append(_f("Children", "positive", "Natal 5th sign rises", "The natal 5th sign rises in the Varsh chart and the 5th receives benefic aspect — childbirth.", "Class 10"))
    n5l = c.nlord(5)
    if c.weak(n5l) and (c.h(n5l) in (6, 8, 12) or c.malefic_link(n5l)):
        F.append(_f("Children", "negative", "Natal 5th lord afflicted", f"The natal 5th lord {n5l} is badly afflicted this year — trouble and worry concerning children.", "Class 10"))
    n5sign = sign_of_house(c.n.lagna_sign, 5)
    if len(c.sign_influence(n5sign, NATURAL_MALEFICS)) >= 2:
        F.append(_f("Children", "caution", "Natal 5th house under malefics", "The natal 5th house falls under at least two malefics this year — children may face problems.", "Class 10"))
    malefic_in_5 = any(m in NATURAL_MALEFICS for m in c.in_house(5))
    if malefic_in_5 or c.malefic_link(l5) or is_combust(v, l5) or c.h(l5) in (6, 8):
        F.append(_f("Children", "caution", "If a pregnancy is involved",
                    "A malefic in or linked to the 5th, or a combust / 6th / 8th-placed 5th lord, flags a risk of "
                    "complications in pregnancy (Mars and Ketu are the key planets) — extra care is advised.", "Class 10"))

    # Disease
    if c.varshesh == "Saturn" and c.h("Saturn") == 6 and (c.malefic_link("Saturn") or len([m for m in NATURAL_MALEFICS if c.h(m) == 6]) > 1):
        F.append(_f("Health", "negative", "Saturn Varshesh in 6th", "Saturn as Varshesh in the 6th with other malefic conditions — diseases or troubles this year.", "Class 10"))
    if L != l6 and connected(v, L, l6):
        F.append(_f("Health", "caution", "Lagnesh connected with 6th lord", "The Lagnesh is connected with the 6th lord — physical problems this year.", "Class 10"))
    if (roga is not None and c.point_link(l6, roga)) or c.h(l6) in (1, 5):
        F.append(_f("Health", "caution", "6th lord active", f"The 6th lord {l6} is linked with the Roga Saham or sits in the Lagna / 5th — it brings problems.", "Class 10"))
    in6 = [hh for hh in range(1, 13) if hh != 6 and c.h(c.lord(hh)) == 6]
    if in6:
        F.append(_f("Health", "caution", "House lords in the 6th",
                    "Lords of house " + ", ".join(str(x) for x in in6) + " are in the 6th — physical problems relating "
                    "to those houses' matters.", "Class 10"))

    # Marriage
    nven = c.n.planets["Venus"].sign
    if c.varshesh == "Venus" and nven == sign_of_house(v.lagna_sign, 7) and c.h("Venus") == 7:
        F.append(_f("Marriage", "positive", "Venus Varshesh in 7th", "Venus as Varshesh in the 7th, in the sign Venus held at birth — marriage.", "Class 10"))
    if nven in (sign_of_house(v.lagna_sign, 1), sign_of_house(v.lagna_sign, 7)):
        F.append(_f("Marriage", "positive", "Natal Venus sign in 1st/7th", "The sign of natal Venus falls in the Varsh 1st or 7th house — a yoga for marriage.", "Class 10"))
    if L != l7 and itthasala(v, L, l7):
        F.append(_f("Marriage", "positive", "Lagnesh–7th lord Itthasala", "Itthasala between the Lagnesh and the 7th lord — a yoga for marriage.", "Class 10"))
    if (c.varshesh == "Mars" and connected(v, "Mars", "Venus")) or (c.varshesh == "Venus" and connected(v, "Venus", "Mars")):
        F.append(_f("Marriage", "positive", "Mars–Venus link through the Varshesh", "Mars (or Venus) as Varshesh connected with the other — marriage happens.", "Class 10"))
    n6l = c.nlord(6)
    if c.h(n6l) == 6 and [b for b in NATURAL_BENEFICS if connected(v, n6l, b)]:
        F.append(_f("Marriage", "positive", "Natal 6th lord in Varsh 6th", "The natal 6th lord in the Varsh 6th with a benefic connection — marriage.", "Class 10"))
    in7 = [p for p in {L, c.varshesh, c.munthesh} if c.h(p) == 7]
    if in7:
        soon = any(connected(v, p, "Moon") for p in in7)
        F.append(_f("Marriage", "positive", "Key planet in the 7th",
                    f"{', '.join(sorted(in7))} in the 7th — a yoga for marriage" + (", and with the Moon connected it comes soon." if soon else "."), "Class 10"))
    if any(m in NATURAL_MALEFICS for m in c.in_house(7)) and c.weak(l7):
        F.append(_f("Marriage", "negative", "Afflicted 7th", "A malefic in the 7th with a weak 7th lord — hardship for the spouse.", "Class 10"))

    # Disputes
    if c.h(L) in (7, 12):
        F.append(_f("Disputes", "negative", f"Lagnesh in house {c.h(L)}", "Lagnesh in the 7th or 12th — court cases or fights tend to be lost.", "Class 10"))
    if c.influence(7, NATURAL_MALEFICS):
        F.append(_f("Disputes", "caution", "Malefic influence on the 7th", "Malefics in or aspecting the 7th favour opponents in disputes.", "Class 10"))
    asp = tajik_aspect(v, L, l7) if L != l7 else None
    if asp and asp["active"] and asp["category"] in FRIENDLY:
        F.append(_f("Disputes", "positive", "Friendly Lagnesh–7th lord aspect", "A friendly Tajik aspect between the Lagnesh and the 7th lord — ongoing disputes get settled.", "Class 10"))

    # Danger / overall
    n8l = c.nlord(8)
    if c.h(n8l) == 8:
        F.append(_f("Health", "negative", "Natal 8th lord in Varsh 8th", "The natal 8th lord occupies the Varsh 8th — the notes treat this as a serious danger signal for health and safety.", "Class 10"))
    trio3 = (L, c.varshesh, c.munthesh)
    if all(c.weak(p) and c.h(p) in (6, 8, 12) for p in trio3) and (L == c.varshesh or connected(v, L, c.varshesh)):
        F.append(_f("Overall", "negative", "Lagnesh, Varshesh and Munthesh all weak", "Varshesh, Lagnesh and Munthesh are weak in bad houses and connected — very bad results.", "Class 10"))

    # Travel
    tr = [p for p in {L, c.varshesh, c.munthesh} if c.h(p) in (3, 9)]
    if tr:
        happy = any(c.influence(c.h(p), NATURAL_BENEFICS) for p in tr)
        F.append(_f("Travel", "positive" if happy else "caution", "Long journeys",
                    f"{', '.join(sorted(tr))} in the 3rd/9th — long journeys; "
                    + ("pleasant, with benefic influence." if happy else "troublesome without benefic influence."), "Class 10"))
    if [p for p in ("Jupiter", "Ketu") if c.h(p) in (3, 9)]:
        F.append(_f("Travel", "info", "Pilgrimage", "Jupiter or Ketu in the 3rd/9th — a pilgrimage is likely.", "Class 10"))
    if [p for p in {L, c.varshesh, c.munthesh} if c.h(p) == 7] or (all(c.h(p) == 9 for p in {L, c.varshesh, c.munthesh}) and c.h("Moon") == 9):
        F.append(_f("Travel", "positive", "Foreign travel", "Munthesh, Varshesh or Lagnesh in the 7th (or all three with the Moon in the 9th) can give foreign travel.", "Class 10"))

    # Fortune
    n8 = [p for p in c.n.planets if c.nh(p) == 8] + [n8l]
    if any(connected(v, p, l9) or c.h(p) == 9 for p in set(n8) if p != l9):
        F.append(_f("Fortune", "negative", "Natal 8th factors touch the 9th", "The natal 8th lord or 8th-house planets connect with the Varsh 9th — luck does not support and the father may face problems.", "Class 10"))
    if c.influence(9, NATURAL_MALEFICS):
        F.append(_f("Fortune", "caution", "Malefic influence on the 9th", "Malefic influence on the 9th house harms fortune.", "Class 10"))
    if L != l9 and connected(v, L, l9):
        F.append(_f("Fortune", "positive", "Lagnesh connected with 9th lord", "The Lagnesh is connected with the 9th lord — a very good year; luck works.", "Class 10"))

    # Career
    if c.h(l10) in (10, 1) or (L != l10 and itthasala(v, L, l10)):
        F.append(_f("Career", "positive", "10th lord well linked", "The 10th lord in the 10th or the Lagna, or in Itthasala with the Lagnesh — good for the job.", "Class 10"))
    if L != l10 and ishraf(v, L, l10):
        F.append(_f("Career", "negative", "Ishraf: Lagnesh and 10th lord", "Ishraf between the Lagnesh and the 10th lord — a yoga for leaving or losing the job.", "Class 10"))
    if c.h(l10) == 8 and c.h(l8) == 10:
        F.append(_f("Career", "negative", "10th–8th lord exchange", "The 10th and 8th lords exchange houses — problems in the profession.", "Class 10"))

    # Expenses
    if L != l12 and itthasala(v, L, l12):
        F.append(_f("Expenses", "negative", "Lagnesh–12th lord Itthasala", "Itthasala between the Lagnesh and the 12th lord — heavy expenses.", "Class 10"))
    if c.h(L) == 12:
        F.append(_f("Health", "caution", "Lagnesh in the 12th", "Lagnesh in the 12th — health problems.", "Class 10"))
    if c.h(L) == 12 and c.h(l2) == 12:
        F.append(_f("Expenses", "negative", "Lagnesh and 2nd lord in the 12th", "Lagnesh and the 2nd lord in the 12th — heavy expenses.", "Class 10"))
    if c.h(l12) == 10:
        F.append(_f("Career", "caution", "12th lord in the 10th", "The 12th lord in the 10th — loss in business/profession, or work through foreign connections.", "Class 10"))
    if muntha_house == 12 and c.h(c.varshesh) == 12 and c.h(L) == 12:
        F.append(_f("Expenses", "negative", "Muntha, Varshesh and Lagnesh in the 12th", "Muntha, Varshesh and Lagnesh in the 12th — very heavy health issues, isolation and heavy expenses.", "Class 10"))
    return F


def _sfx(n: int) -> str:
    return "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
