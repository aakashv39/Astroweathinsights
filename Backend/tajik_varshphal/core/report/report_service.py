"""
Report service — runs the Tajik Varshaphal pipeline and renders the PDF.

Every step follows "Tajik VarshPhal_final.docx" (class notes at the repo root):
  Varsh Pravesh (solar return) → Muntha / Munthesh → Panch-Vargiya & Harsha Bala
  → Varshesh from the five office-bearers → Tajik aspects → 16 yogas
  → Sahams (+ strength & timing) → Class 7/9/10 readings → PDF.
"""

from __future__ import annotations

import os
from typing import Optional

from tajik_varshphal.core.aspects import analyze_chart_aspects
from tajik_varshphal.core.dignity import SIGN_LORD, is_day_chart
from tajik_varshphal.core.doc_rules import Ctx, evaluate
from tajik_varshphal.core.ephemeris import compute_chart
from tajik_varshphal.core.harsh_bala import harsha_bala
from tajik_varshphal.core.muntha import calculate_muntha
from tajik_varshphal.core.panch_vargiya import panch_vargiya_bala
from tajik_varshphal.core.report.pdf_generator import export_pdf
from tajik_varshphal.core.sahama import compute_all_sahamas
from tajik_varshphal.core.sahama_analysis import analyse_sahams
from tajik_varshphal.core.varshesh import find_varshesh
from tajik_varshphal.core.yogas import evaluate_yogas


def build_report(birth_date: str, birth_time: str, lat: float, lon: float, timezone: str,
                 target_year: int, client_name: str = "Client", place_name: Optional[str] = None) -> dict:
    natal = compute_chart(date=birth_date, time=birth_time, lat=lat, lon=lon, timezone=timezone)
    varsh = compute_chart(date=birth_date, time=birth_time, lat=lat, lon=lon, timezone=timezone,
                          solar_return_year=target_year)

    muntha_sign, _ = calculate_muntha(natal_chart=natal, varsh_year=target_year,
                                      birth_year=int(birth_date.split("-")[0]))
    munthesh = SIGN_LORD[muntha_sign]

    bala = panch_vargiya_bala(varsh)
    harsha = harsha_bala(varsh)
    varshesh = find_varshesh(varsh, natal, bala, munthesh)
    yogas = evaluate_yogas(varsh, bala)
    active_aspects, inactive_aspects = analyze_chart_aspects(varsh)

    sahams = compute_all_sahamas(varsh)
    natal_bala, natal_harsha = panch_vargiya_bala(natal), harsha_bala(natal)
    saham_info = analyse_sahams(varsh, bala, harsha, sahams, varshesh["varshesh"],
                                natal_chart=natal, natal_sahams=compute_all_sahamas(natal),
                                natal_bala=natal_bala, natal_harsha=natal_harsha)

    day = is_day_chart(varsh)
    findings = evaluate(Ctx(varsh, natal, bala, harsha, varshesh["varshesh"], muntha_sign, munthesh,
                            sahams, yogas, day))

    return {
        "client_name": client_name, "place_name": place_name, "year": target_year,
        "birth": {"date": birth_date, "time": birth_time, "lat": lat, "lon": lon, "timezone": timezone},
        "natal": natal, "varsh": varsh, "day": day,
        "bala": bala, "harsha": harsha, "varshesh": varshesh,
        "muntha_sign": muntha_sign, "munthesh": munthesh,
        "aspects": active_aspects, "inactive_aspects": inactive_aspects,
        "yogas": yogas, "sahams": sahams, "saham_info": saham_info, "findings": findings,
    }


def run_report_pipeline(
    birth_date: str,        # "YYYY-MM-DD"
    birth_time: str,        # "HH:MM"
    lat: float,
    lon: float,
    timezone: str,          # "+05:30"
    target_year: int,
    client_name: str = "Client",
    output_path: Optional[str] = None,
    place_name: Optional[str] = None,
) -> str:
    """Run the full pipeline and write the PDF. Returns the PDF path."""
    report = build_report(birth_date, birth_time, lat, lon, timezone, target_year, client_name, place_name)
    if not output_path:
        safe_name = client_name.replace(" ", "_")
        output_path = os.path.join(os.getcwd(), f"Varshphal_Report_{target_year}_{safe_name}.pdf")
    export_pdf(output_path, report)
    return output_path


if __name__ == "__main__":
    print(run_report_pipeline("1995-05-15", "14:30", 28.6139, 77.2090, "+05:30", 2025, "Test User"))
