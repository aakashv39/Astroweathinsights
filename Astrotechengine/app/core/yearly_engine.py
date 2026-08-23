"""
Yearly View Engine — macro/multi-month risk indicator.
From "My Notes (2).docx" (lines 155-156):
  When Rahu, Ketu, Jupiter, Saturn, and Uranus cluster together (conjunct or
  mutually aspecting) in the relevant houses, a large Mandi follows (COVID-
  scale, if all combine). The notes hedge this as "mota mota" (rough) and
  cross-reference India's natal chart for a fuller read.

IMPORTANT — simplified scope: the notes' full version cross-references
India's Independence natal chart (birth data not included in this document),
which this engine does not have, so the house-based reading isn't built.
What IS implemented: a straightforward clustering check — how many of
{Rahu, Ketu, Jupiter, Saturn, Uranus} are within a tight orb of each other
right now, regardless of house. Treat this as a rough macro-risk flag per
the notes' own caveat, not a precise signal, and not wired into the daily
`final_score()` — this is a multi-month/yearly-horizon indicator, not a
daily one.
"""
CLUSTER_PLANETS = ["rahu", "ketu", "jupiter", "saturn", "uranus"]
CLUSTER_ORB = 15  # degrees — loose orb appropriate for a multi-month view


def _angular_diff(d1: float, d2: float) -> float:
    diff = abs(d1 - d2) % 360
    return min(diff, 360 - diff)


def evaluate_yearly_view(planets: dict) -> dict:
    """
    planets: dict of planet name -> {degree, rashi}.
    Finds clusters (mutually within CLUSTER_ORB) among the 5 macro-risk
    planets. 3+ clustered together is flagged as elevated macro risk.
    """
    present = [p for p in CLUSTER_PLANETS if p in planets]
    pairs = []
    for i in range(len(present)):
        for j in range(i + 1, len(present)):
            p1, p2 = present[i], present[j]
            diff = _angular_diff(planets[p1]["degree"], planets[p2]["degree"])
            if diff <= CLUSTER_ORB:
                pairs.append({"planet1": p1, "planet2": p2, "orb": round(diff, 2)})

    # Planets that appear in at least one close pair are "in the cluster".
    clustered = sorted({p for pair in pairs for p in (pair["planet1"], pair["planet2"])})

    if len(clustered) >= 3:
        risk = "Elevated macro risk"
    elif len(clustered) == 2:
        risk = "Mild — partial clustering"
    else:
        risk = "No significant clustering"

    return {
        "clustered_planets": clustered,
        "cluster_pairs": pairs,
        "risk_level": risk,
        "note": (
            "Rough multi-month/yearly indicator per the source notes' own hedge "
            "(\"mota mota\") — not a daily signal, and doesn't yet cross-reference "
            "India's natal chart as the full notes describe (chart data not supplied)."
        ),
    }
