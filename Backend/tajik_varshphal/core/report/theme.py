"""
Visual theme for the Tajik Varshaphal PDF.

Mirrors the Brighu-Nandi-Nadi report (Backend/Brighu-Nandi-Nadi/pdf_report.py)
so both products look like one family, and both follow the AstroTechWealth
site palette (Frontend/src/index.css: --color-gold #d97706 on slate ink):
warm amber accents on ink-navy, cream card surfaces, serif display headings
over sans body, deep-teal "insight" accents.

Kept as a separate copy rather than imported from Brighu-Nandi-Nadi because
that folder is its own repository (and not an importable package name).
If the palette changes, update both files.
"""

from __future__ import annotations

import re

from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# ── Palette (identical hex values to the BNN report) ──────────────────────
INK_HEX = "#1A1F2E"
MUTED_HEX = "#6B7280"
PRIMARY_HEX = "#D97706"
PRIMARY_DARK_HEX = "#9A5B0A"
TEAL_HEX = "#0F5E56"
ENEMY_HEX = "#B3432C"

INK = colors.HexColor(INK_HEX)
MUTED = colors.HexColor(MUTED_HEX)
PRIMARY = colors.HexColor(PRIMARY_HEX)
PRIMARY_DARK = colors.HexColor(PRIMARY_DARK_HEX)
PRIMARY_LIGHT = colors.HexColor("#F3B65B")
CREAM = colors.HexColor("#FFF8EF")
CREAM_BORDER = colors.HexColor("#F0DCC0")
GRID_COLOR = colors.HexColor("#E9DCC8")
ROW_ALT_BG = colors.HexColor("#FFF9F0")
AMBER_TINT = colors.HexColor("#FBEFDC")
TEAL = colors.HexColor(TEAL_HEX)
TEAL_LIGHT = colors.HexColor("#DCEEEA")
ENEMY = colors.HexColor(ENEMY_HEX)
ENEMY_LIGHT = colors.HexColor("#F6E2DC")
TRACK_BG = colors.HexColor("#EFE6D8")

CONTENT_WIDTH = 18 * cm  # A4 (21cm) minus 1.5cm side margins

# ── Type scale ────────────────────────────────────────────────────────────
STYLES = getSampleStyleSheet()
_S = STYLES
_S.add(ParagraphStyle(name="TVBrand", parent=_S["Normal"], fontName="Times-Bold", fontSize=15, textColor=INK, leading=18))
_S.add(ParagraphStyle(name="TVTitle", parent=_S["Title"], fontName="Times-Bold", fontSize=28, leading=33, textColor=INK, alignment=TA_LEFT, spaceAfter=8))
_S.add(ParagraphStyle(name="TVSubtitle", parent=_S["Normal"], fontName="Helvetica", fontSize=12, leading=16, spaceAfter=4, textColor=MUTED))
_S.add(ParagraphStyle(name="TVH1", parent=_S["Heading1"], fontName="Times-Bold", fontSize=18, leading=21, spaceBefore=6, spaceAfter=4, textColor=INK))
_S.add(ParagraphStyle(name="TVH2", parent=_S["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, spaceBefore=14, spaceAfter=6, textColor=PRIMARY_DARK))
_S.add(ParagraphStyle(name="TVH2Teal", parent=_S["TVH2"], textColor=TEAL))
_S.add(ParagraphStyle(name="TVBody", parent=_S["BodyText"], fontName="Helvetica", fontSize=10, leading=13.5, textColor=INK, spaceAfter=4))
_S.add(ParagraphStyle(name="TVBullet", parent=_S["BodyText"], fontName="Helvetica", leftIndent=14, textColor=INK, spaceAfter=2))
_S.add(ParagraphStyle(name="TVBullet2", parent=_S["BodyText"], fontName="Helvetica", leftIndent=28, fontSize=9, textColor=INK, spaceAfter=1))
_S.add(ParagraphStyle(name="TVNote", parent=_S["BodyText"], fontName="Helvetica", fontSize=8, leading=10.5, textColor=MUTED, spaceAfter=6))
_S.add(ParagraphStyle(name="TVCell", parent=_S["BodyText"], fontName="Helvetica", fontSize=8, leading=10.5, textColor=INK, spaceAfter=0))
_S.add(ParagraphStyle(name="TVCardLabel", parent=_S["Normal"], fontName="Helvetica-Bold", fontSize=7.5, textColor=MUTED, leading=10))
_S.add(ParagraphStyle(name="TVCardValue", parent=_S["Normal"], fontName="Helvetica-Bold", fontSize=11, textColor=INK, leading=14))
_S.add(ParagraphStyle(name="TVPill", parent=_S["Normal"], fontName="Helvetica-Bold", fontSize=7.5, textColor=PRIMARY_DARK, alignment=TA_CENTER))
_S.add(ParagraphStyle(name="TVPillLight", parent=_S["TVPill"], textColor=colors.white))
_S.add(ParagraphStyle(name="TVTOC1", parent=_S["Normal"], fontName="Helvetica-Bold", fontSize=11.5, textColor=INK, spaceBefore=8, leading=15))
_S.add(ParagraphStyle(name="TVTOC2", parent=_S["Normal"], fontName="Helvetica", fontSize=9.5, textColor=MUTED, leftIndent=14, spaceBefore=2, leading=12))

_FLUSH = [
    ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ("TOPPADDING", (0, 0), (-1, -1), 0),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
]


def p(text: str, style: str = "TVBody") -> Paragraph:
    return Paragraph(text, STYLES[style])


def h1(text: str) -> list:
    """Section heading + amber rule. TVH1 paragraphs also feed the TOC."""
    return [p(text, "TVH1"), HRFlowable(width="100%", thickness=1.4, color=PRIMARY, spaceBefore=0, spaceAfter=10, lineCap="round")]


def table_style(header_rows: int = 1, header_bg: colors.Color = PRIMARY) -> TableStyle:
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, header_rows - 1), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, header_rows - 1), colors.white),
        ("FONTNAME", (0, 0), (-1, header_rows - 1), "Helvetica-Bold"),
        ("FONTNAME", (0, header_rows), (-1, -1), "Helvetica"),
        ("TEXTCOLOR", (0, header_rows), (-1, -1), INK),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, GRID_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, header_rows), (-1, -1), [colors.white, ROW_ALT_BG]),
    ])


def flush_row(cells: list, widths: list, valign: str = "TOP") -> Table:
    """A borderless, padding-free row used to lay components side by side."""
    t = Table([cells], colWidths=widths)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), valign)] + _FLUSH))
    return t


def brand_mark(diameter: float = 14) -> Drawing:
    d = Drawing(diameter, diameter)
    r = diameter / 2
    d.add(Circle(r, r, r, fillColor=PRIMARY, strokeColor=None))
    d.add(Circle(r, r, r * 0.38, fillColor=colors.white, strokeColor=None))
    return d


def stat_card(label: str, value: str, width: float) -> Table:
    card = Table([[[p(label.upper(), "TVCardLabel"), Spacer(1, 3), p(value, "TVCardValue")]]], colWidths=[width])
    card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CREAM),
        ("BOX", (0, 0), (-1, -1), 0.8, CREAM_BORDER),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return card


def card_row(cards: list[tuple[str, str]], card_w: float = 5.6 * cm, gap: float = 0.4 * cm) -> Table:
    cells, widths = [], []
    for i, (label, value) in enumerate(cards):
        if i:
            cells.append("")
            widths.append(gap)
        cells.append(stat_card(label, value, card_w))
        widths.append(card_w)
    return flush_row(cells, widths)


# 20pt = 10pt left + 10pt right cell padding; +3pt slack so short words
# ("Critical") never wrap from sub-point rounding.
_PILL_FONT, _PILL_SIZE, _PILL_PAD = "Helvetica-Bold", 7.5, 23


def pill_width(text: str) -> float:
    plain = re.sub(r"<[^>]+>", "", text).replace("&nbsp;", " ").replace("&amp;", "&").replace("&middot;", "·")
    return stringWidth(plain, _PILL_FONT, _PILL_SIZE) + _PILL_PAD


def pill(text: str, fill: colors.Color = colors.white, text_color: colors.Color = PRIMARY_DARK,
         border: colors.Color = PRIMARY_LIGHT) -> Table:
    style = "TVPillLight" if text_color == colors.white else "TVPill"
    para = Paragraph(text, ParagraphStyle(f"pill-{text_color}", parent=STYLES[style], textColor=text_color))
    t = Table([[para]], colWidths=[pill_width(text)])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), fill),
        ("BOX", (0, 0), (-1, -1), 0.9, border),
        ("ROUNDEDCORNERS", [10, 10, 10, 10]),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return t


def pill_row(pills: list[Table], gap: float = 0.3 * cm) -> Table:
    cells, widths = [], []
    for i, pl in enumerate(pills):
        if i:
            cells.append("")
            widths.append(gap)
        cells.append(pl)
        widths.append(pl._colWidths[0])
    return flush_row(cells, widths, valign="MIDDLE")


# Tone → (fill, text, border) used for strength / rating / yoga pills.
TONES = {
    "excellent": (TEAL, colors.white, TEAL),
    "strong": (TEAL_LIGHT, INK, TEAL),
    "moderate": (CREAM, INK, CREAM_BORDER),
    "weak": (ENEMY_LIGHT, INK, ENEMY),
    "critical": (ENEMY, colors.white, ENEMY),
}
TONE_ACCENT = {"excellent": TEAL, "strong": TEAL, "moderate": PRIMARY, "weak": ENEMY, "critical": ENEMY}
TONE_TINT = {"excellent": TEAL_LIGHT, "strong": TEAL_LIGHT, "moderate": AMBER_TINT, "weak": ENEMY_LIGHT, "critical": ENEMY_LIGHT}


def tone_pill(text: str, tone: str) -> Table:
    fill, txt, border = TONES[tone]
    return pill(text, fill, txt, border)


def progress_bar(fraction: float, width: float, height: float = 9, fill: colors.Color = TEAL) -> Drawing:
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=TRACK_BG, strokeColor=CREAM_BORDER, strokeWidth=0.6, rx=height / 2, ry=height / 2))
    fill_w = max(height, width * max(0.0, min(1.0, fraction)))
    d.add(Rect(0, 0, fill_w, height, fillColor=fill, strokeColor=None, rx=height / 2, ry=height / 2))
    return d


def accent_card(accent: colors.Color, flowables: list, tint: colors.Color | None = None,
                width: float = CONTENT_WIDTH) -> Table:
    """Left colour rail + optional soft tint (BNN timeline-card pattern)."""
    box = Table([[flowables]], colWidths=[width])
    cmds = [
        ("LINEBEFORE", (0, 0), (0, 0), 3, accent),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]
    if tint is not None:
        cmds.append(("BACKGROUND", (0, 0), (-1, -1), tint))
    box.setStyle(TableStyle(cmds))
    return box


# ── Kundli diagrams (same geometry as the BNN report) ─────────────────────
PLANET_ABBR = {"Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju",
               "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"}

_NI_SQUARE = [(0, 0), (100, 0), (100, 100), (0, 100)]
_NI_DIAMOND = [(50, 100), (100, 50), (50, 0), (0, 50)]
_NI_HOUSE_POS = {
    1: (50, 78), 2: (33, 88), 3: (12, 75), 4: (22, 50), 5: (12, 25), 6: (25, 14),
    7: (50, 22), 8: (75, 14), 9: (88, 25), 10: (78, 50), 11: (88, 75), 12: (75, 86),
}
_SI_GRID = [[12, 1, 2, 3], [11, None, None, 4], [10, None, None, 5], [9, 8, 7, 6]]


def _labels(names: list[str], retro: dict[str, bool]) -> str:
    # "(R)" rather than the retrograde glyph, which base Helvetica can't render
    return " ".join(PLANET_ABBR.get(n, n[:2]) + ("(R)" if retro.get(n) else "") for n in names)


def north_indian_chart(lagna_sign: int, planets_by_sign: dict[int, list[str]], retro: dict[str, bool]) -> Drawing:
    scale, off = 2.0, 20
    size = 100 * scale + 2 * off
    pt = lambda x, y: (off + x * scale, off + y * scale)  # noqa: E731
    d = Drawing(size, size)
    for ring in (_NI_SQUARE, _NI_DIAMOND):
        for i in range(len(ring)):
            (x1, y1), (x2, y2) = pt(*ring[i]), pt(*ring[(i + 1) % len(ring)])
            d.add(Line(x1, y1, x2, y2, strokeColor=INK, strokeWidth=1.1))
    for a, b in [((0, 0), (100, 100)), ((100, 0), (0, 100))]:
        (x1, y1), (x2, y2) = pt(*a), pt(*b)
        d.add(Line(x1, y1, x2, y2, strokeColor=INK, strokeWidth=1.1))
    for house, (lx, ly) in _NI_HOUSE_POS.items():
        sign = ((lagna_sign + house - 2) % 12) + 1
        x, y = pt(lx, ly)
        d.add(String(x, y + 5, str(sign), fontSize=9, fontName="Helvetica-Bold", fillColor=INK, textAnchor="middle"))
        names = planets_by_sign.get(sign, [])
        if names:
            fs = 6.5 if len(names) <= 2 else 5.2
            d.add(String(x, y - 7, _labels(names, retro), fontSize=fs, fontName="Helvetica", fillColor=INK, textAnchor="middle"))
        if house == 1:
            d.add(String(x, y + 15, "Asc", fontSize=7, fontName="Helvetica-Oblique", textAnchor="middle", fillColor=PRIMARY_DARK))
    return d


def south_indian_chart(lagna_sign: int, planets_by_sign: dict[int, list[str]], retro: dict[str, bool]) -> Drawing:
    cell, origin = 45, 15
    size = origin * 2 + cell * 4
    d = Drawing(size, size)
    for i in range(5):
        x = y = origin + i * cell
        d.add(Line(x, origin, x, origin + 4 * cell, strokeColor=INK, strokeWidth=1.1))
        d.add(Line(origin, y, origin + 4 * cell, y, strokeColor=INK, strokeWidth=1.1))
    for row in range(4):
        for col in range(4):
            sign = _SI_GRID[row][col]
            if sign is None:
                continue
            x, y = origin + col * cell, origin + (3 - row) * cell
            cx, cy = x + cell / 2, y + cell / 2
            d.add(String(cx, cy + cell * 0.16, str(sign), fontSize=8, fontName="Helvetica-Bold", fillColor=INK, textAnchor="middle"))
            names = planets_by_sign.get(sign, [])
            if names:
                fs = 6 if len(names) <= 3 else 5
                d.add(String(cx, cy - cell * 0.22, _labels(names, retro), fontSize=fs, fontName="Helvetica", fillColor=INK, textAnchor="middle"))
            if sign == lagna_sign:
                d.add(Line(x, y, x + cell * 0.35, y + cell * 0.35, strokeColor=PRIMARY_DARK, strokeWidth=1.3))
    return d


# ── Page frame + clickable TOC (BNN pattern) ──────────────────────────────
def make_page_decorator(footer_label: str):
    def decorate(canvas, doc) -> None:
        canvas.saveState()
        page_w, page_h = doc.pagesize
        canvas.setFillColor(PRIMARY)
        canvas.rect(0, page_h - 0.3 * cm, page_w, 0.3 * cm, fill=1, stroke=0)
        canvas.setStrokeColor(CREAM_BORDER)
        canvas.setLineWidth(0.7)
        canvas.line(1.5 * cm, 1.6 * cm, page_w - 1.5 * cm, 1.6 * cm)
        canvas.setFillColor(PRIMARY)
        canvas.circle(1.5 * cm + 0.09 * cm, 1.15 * cm, 0.09 * cm, fill=1, stroke=0)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(INK)
        canvas.drawString(1.5 * cm + 0.32 * cm, 1.1 * cm, footer_label)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(page_w - 1.5 * cm, 1.1 * cm, f"Page {doc.page}")
        canvas.restoreState()
    return decorate


class ReportDocTemplate(SimpleDocTemplate):
    """Bookmarks every TVH1 heading and feeds it to the TableOfContents."""

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "TVH1":
            text = flowable.getPlainText()
            key = "toc-" + re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text.replace("—", "-").replace("–", "-"), key, level=0, closed=False)
            self.notify("TOCEntry", (0, text, self.page, key))
