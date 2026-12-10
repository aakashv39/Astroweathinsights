"""
Regression tests for the Tajik engine against "Tajik VarshPhal_final.docx"
and against Jagannatha Hora output.

Run:  cd Backend && python -m pytest tajik_varshphal/tests
"""

from types import SimpleNamespace

import pytest

from tajik_varshphal.core.aspects import category, deeptansh_limit
from tajik_varshphal.core.dignity import SIGN_LORD, is_day_chart
from tajik_varshphal.core.ephemeris import compute_chart
from tajik_varshphal.core.harsh_bala import harsha_bala
from tajik_varshphal.core.muntha import calculate_muntha
from tajik_varshphal.core.panch_vargiya import classify_vb, panch_vargiya_bala
from tajik_varshphal.core.sahama import saham
from tajik_varshphal.core.sahama_analysis import window_days
from tajik_varshphal.core.varshesh import find_varshesh, tri_rashi_pati

JAMMU = dict(date="1986-11-16", time="10:45", lat=32.7266, lon=74.8570, timezone="+05:30")


@pytest.fixture(scope="module")
def jammu_2025():
    return compute_chart(**JAMMU, solar_return_year=2025)


@pytest.fixture(scope="module")
def jammu_natal():
    return compute_chart(**JAMMU)


def test_panch_vargiya_matches_jagannatha_hora(jammu_2025):
    """JHora Pancha-vargeeya values for this native's 2025 Varshaphal."""
    jhora = {"Sun": 5.24, "Moon": 5.07, "Mars": 13.89, "Mercury": 9.12, "Jupiter": 12.39, "Venus": 10.57, "Saturn": 6.05}
    bala = panch_vargiya_bala(jammu_2025)
    for planet, expected in jhora.items():
        assert bala[planet]["VB"] == pytest.approx(expected, abs=0.01), planet


def test_viswa_bala_is_z_over_4(jammu_2025):
    for b in panch_vargiya_bala(jammu_2025).values():
        assert b["VB"] == pytest.approx(b["Z"] / 4)


@pytest.mark.parametrize("vb,band", [(16, "Prakrami"), (12, "Poorna Bali"), (7, "Madhyam Bali"), (3, "Nirbali")])
def test_vb_bands(vb, band):
    assert classify_vb(vb)[0] == band


def test_punya_saham_doc_example():
    """Class 8 screenshot: Moon 9s6°48' − Sun 3s9°42' + Lagna 3s27°9' = 9s24°15' (Capricorn 24°15')."""
    moon, sun, lagna = 270 + 6 + 48 / 60, 90 + 9 + 42 / 60, 90 + 27 + 9 / 60
    lon, added = saham(moon, sun, lagna)
    assert not added
    assert lon == pytest.approx(270 + 24 + 15 / 60, abs=1 / 60)


def test_saham_adds_one_sign_when_lagna_outside():
    lon, added = saham(100.0, 50.0, 200.0)       # 200 is not between 50 → 100
    assert added and lon == pytest.approx(280.0)


def test_saham_timing_doc_example():
    """Class 8: saham 3s27°22', Moon (lord) 1s9°38' → A = 77°44' → 70 to 85 days in the notes.
    (The notes multiply 77.44 — 77°44' written as a decimal; with 77.73° the window is 70.0 – 85.5.)"""
    a, d0, d1 = window_days(90 + 27 + 22 / 60, 30 + 9 + 38 / 60)
    assert a == pytest.approx(77 + 44 / 60, abs=0.01)
    assert d0 == pytest.approx(70.0, abs=0.1)
    assert d1 == pytest.approx(85.5, abs=0.1)


@pytest.mark.parametrize("dist,cat", [(5, "open_friend"), (9, "open_friend"), (3, "hidden_friend"), (11, "hidden_friend"),
                                      (1, "open_enemy"), (7, "open_enemy"), (4, "hidden_enemy"), (10, "hidden_enemy"),
                                      (2, None), (12, None), (6, None), (8, None)])
def test_tajik_aspect_categories(dist, cat):
    assert category(1, dist) == cat


def test_deeptansh_doc_example():
    """Class 2: Sun (15) + Jupiter (9) → 24 / 2 = 12°."""
    assert deeptansh_limit("Sun", "Jupiter") == 12


def test_muntha_rule(jammu_natal):
    """(completed years + 1) mod 12, counted from the natal Lagna (Sagittarius)."""
    sign, _ = calculate_muntha(jammu_natal, 2026, 1986)        # 40 years → 5th from Sagittarius
    assert sign == 1


def test_tri_rashi_pati_table():
    assert tri_rashi_pati(1, True) == "Sun" and tri_rashi_pati(1, False) == "Jupiter"
    assert tri_rashi_pati(12, True) == "Moon"


def test_varshesh_rejects_planet_in_8th(jammu_2025, jammu_natal):
    """2025: Jupiter is the strongest office-bearer but sits 8th from the Lagna, so it cannot be Lord of the Year."""
    bala = panch_vargiya_bala(jammu_2025)
    munthesh = SIGN_LORD[calculate_muntha(jammu_natal, 2025, 1986)[0]]
    res = find_varshesh(jammu_2025, jammu_natal, bala, munthesh)
    assert res["candidates"]["Jupiter"]["house"] == 8 and not res["candidates"]["Jupiter"]["qualified"]
    assert res["varshesh"] == "Venus"


def test_harsha_bala_max_20(jammu_2025):
    for h in harsha_bala(jammu_2025).values():
        assert 0 <= h["score"] <= 20 and h["score"] % 5 == 0


def test_day_chart_exact():
    chart = SimpleNamespace(lagna_degree=0.0, planets={"Sun": SimpleNamespace(longitude=270.0)})
    assert is_day_chart(chart)              # Sun at MC → day
    chart.planets["Sun"].longitude = 90.0   # Sun at IC → night
    assert not is_day_chart(chart)
