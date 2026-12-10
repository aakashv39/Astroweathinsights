"""
Bridge to the Bhrigu Nandi Nadi engine (Backend/Brighu-Nandi-Nadi).

The engine is a set of top-level modules, not a package, so its folder is put
on sys.path. Only `full_report` (and what it imports) is loaded: no FastAPI app,
no Gradio, no Anthropic client.
"""

from __future__ import annotations

import sys
from pathlib import Path

from app.core.config import BACKEND_DIR

BNN_DIR = BACKEND_DIR / "Brighu-Nandi-Nadi"


def _load_builder():
    if str(BNN_DIR) not in sys.path:
        sys.path.append(str(BNN_DIR))
    from full_report import build_full_report_pdf
    return build_full_report_pdf


def generate_bnn_report(details: dict, output_path: Path) -> Path:
    """Build the full BNN PDF for validated BnnBirthDetails and write it to output_path.

    Synchronous and CPU-bound (about 10 s); run it in a thread.
    """
    build = _load_builder()
    pdf_bytes = build(
        year=details["year"], month=details["month"], day=details["day"],
        hour=details["hour"], minute=details.get("minute", 0),
        timezone_offset=details["timezone_offset"],
        latitude=details["latitude"], longitude=details["longitude"],
        place_name=details.get("place_name"),
        client_name=details.get("client_name"),
    )
    output_path = Path(output_path)
    output_path.write_bytes(pdf_bytes)
    return output_path
