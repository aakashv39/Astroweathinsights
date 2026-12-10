"""
Tajik Varshaphal PDF — content follows "Tajik VarshPhal_final.docx" section by
section; styling matches the Brighu-Nandi-Nadi report and the site (theme.py).

Entry point: export_pdf(filename, report) where `report` comes from
report_service.build_report().
"""

from __future__ import annotations

import datetime as _dt
import re
from collections import OrderedDict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle
from reportlab.platypus.tableofcontents import TableOfContents

from tajik_varshphal.core.aspects import CATEGORY_LABEL, FRIENDLY
from tajik_varshphal.core.dignity import (
    ALL_PLANETS, HOUSE_TOPICS, PLANETS7, SIGN_LORD, SIGN_NAMES, dignity_label, house_of, is_combust,
)
from tajik_varshphal.core.report.theme import (
    CONTENT_WIDTH, CREAM, CREAM_BORDER, ENEMY, INK, PRIMARY_HEX, STYLES, TEAL, TONE_ACCENT, TONE_TINT,
    ReportDocTemplate, accent_card, brand_mark, card_row, flush_row, h1, make_page_decorator,
    north_indian_chart, p, pill, pill_row, progress_bar, south_indian_chart, table_style, tone_pill,
)

TONE_MAP = {"positive": ("Favourable", "strong"), "negative": ("Unfavourable", "weak"),
            "caution": ("Caution", "moderate"), "info": ("Note", "moderate")}
BAND_TONE = {"Prakrami": "excellent", "Poorna Bali": "strong", "Madhyam Bali": "moderate", "Nirbali": "weak"}
HARSHA_TONE = {"Poorna Bali": "excellent", "Moderate": "strong", "Weak": "moderate", "Nirbal": "weak"}
SAHAM_TONE = {"strong": "strong", "medium": "moderate", "weak": "weak"}
INDICATION_TOPICS = ["Overall", "Health", "Wealth", "Career", "Marriage", "Children", "Property", "Fortune",
                     "Travel", "Disputes", "Expenses", "Relationships"]
SAHAM_MEANING = {
    "Punya": "General fortune and merit", "Raja": "Status, power and authority", "Pitru": "Father and elders",
    "Yasas": "Fame and reputation", "Matru": "Mother and home", "Putra": "Children and creativity",
    "Karma": "Professional activities and deeds", "Roga": "Health issues or debts", "Bandhu": "Relatives and community",
    "Mrityu": "Critical transformations or losses", "Foreign": "Travel and foreign associations",
    "Wealth": "Financial gains and possessions", "Vivaha": "Marriage and partnerships",
    "Karya Siddhi": "Success in undertakings", "Prasav": "Childbirth (timing of delivery)",
    "Vyapara": "Trade and business", "Shatru": "Enemies and competition",
}


# ── helpers ────────────────────────────────────────────────────────────────
def _dms(deg: float) -> str:
    total = round(deg * 3600)
    d, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{d}°{m:02d}'{s:02d}\""


def _sfx(n: int) -> str:
    return "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def _esc(text: str) -> str:
    return re.sub(r"&(?!#?\w+;)", "&amp;", text)


def _planets_by_sign(chart) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    for name in ALL_PLANETS:
        out.setdefault(chart.planets[name].sign, []).append(name)
    return out


def _fmt_birth(b: dict) -> str:
    d = _dt.datetime.fromisoformat(f"{b['date']}T{b['time']}")
    return f"{d.strftime('%d %b %Y')} &middot; {d.strftime('%H:%M')} (UTC{b['timezone']})"


def _fmt_place(b: dict, place_name) -> str:
    if place_name:
        return place_name
    lat, lon = b["lat"], b["lon"]
    return f"{abs(lat):.2f}°{'N' if lat >= 0 else 'S'}, {abs(lon):.2f}°{'E' if lon >= 0 else 'W'}"


def _table(rows, widths, style=None):
    t = Table(rows, repeatRows=1, colWidths=widths)
    t.setStyle(style or table_style())
    return t


def _cell(text):
    return p(_esc(str(text)), "TVCell")


def _finding_card(f: dict) -> list:
    label, tone = TONE_MAP[f["tone"]]
    head = flush_row([p(f"<b>{_esc(f['title'])}</b>"), tone_pill(label, tone)],
                     [CONTENT_WIDTH - 4.4 * cm, 2.6 * cm], valign="MIDDLE")
    body = [head, Spacer(1, 3), p(_esc(f["text"])), p(f"Source: notes, {f['basis']}", "TVNote")]
    tint = TONE_TINT[tone] if f["tone"] in ("positive", "negative") else None
    return [accent_card(TONE_ACCENT[tone], body, tint), Spacer(1, 0.2 * cm)]


def _heading_with_cards(title: str, fs: list) -> list:
    """H2 heading kept on the same page as its first card."""
    out = [KeepTogether([p(_esc(title), "TVH2")] + _finding_card(fs[0]))]
    for f in fs[1:]:
        out += _finding_card(f)
    return out


def _findings(report, topics):
    return [f for f in report["findings"] if f["topic"] in topics]


# ── sections ───────────────────────────────────────────────────────────────
def _cover(r):
    v, n, vs = r["varsh"], r["natal"], r["varshesh"]
    sr = v.solar_return_datetime
    story = [Spacer(1, 2 * cm),
             flush_row([brand_mark(16), p("Tajik Varshaphal", "TVBrand")], [0.7 * cm, 10 * cm], valign="MIDDLE"),
             Spacer(1, 1.1 * cm),
             p(f'Your {r["year"]} <font color="{PRIMARY_HEX}">Varshaphal</font> Report', "TVTitle"),
             p("Tajik Annual Solar-Return Reading &mdash; Muntha, Varshesh, Panch-Vargiya Bala, 16 Yogas, "
               "Sahams &amp; Annual Indications", "TVSubtitle"),
             Spacer(1, 1.0 * cm),
             card_row([("Prepared For", _esc(r["client_name"])), ("Birth Date &amp; Time", _fmt_birth(r["birth"])),
                       ("Place of Birth", _esc(_fmt_place(r["birth"], r["place_name"])))]),
             Spacer(1, 0.6 * cm),
             pill_row([pill("SIDEREAL &middot; LAHIRI AYANAMSA"), pill("WHOLE-SIGN HOUSES"),
                       pill("TAJIK &middot; VARSHAPHAL METHOD")]),
             Spacer(1, 0.6 * cm),
             card_row([("Varsh Pravesh", f"{sr.strftime('%d %b %Y')} &middot; {sr.strftime('%H:%M')}"),
                       ("Varsh Lagna", f"{SIGN_NAMES[v.lagna_sign]} {_dms(v.lagna_degree % 30)}"),
                       ("Varshesh (Year Lord)", vs["varshesh"])]),
             Spacer(1, 0.4 * cm),
             card_row([("Natal Lagna", f"{SIGN_NAMES[n.lagna_sign]} {_dms(n.lagna_degree % 30)}"),
                       ("Muntha", f"{SIGN_NAMES[r['muntha_sign']]} &middot; House {house_of(v.lagna_sign, r['muntha_sign'])}"),
                       ("Munthesh", r["munthesh"])]),
             Spacer(1, 0.8 * cm),
             p(f"Report generated {_dt.datetime.now().strftime('%d %B %Y')}", "TVNote")]
    return story


def _toc():
    toc = TableOfContents()
    toc.levelStyles = [STYLES["TVTOC1"], STYLES["TVTOC2"]]
    return h1("Table of Contents") + [toc]


def _glance(r):
    story = h1("Year at a Glance")
    story.append(p("Tajik Varshaphal is a complement to the Parashari system &mdash; a magnifying glass on one year "
                   "of life, read from the chart cast for the moment the Sun returns to its exact natal position "
                   "(Varsh Pravesh). The year is read through the Muntha, the Munthesh and the Lord of the Year; "
                   "the annual chart only shows what the birth chart already promises."))
    story.append(Spacer(1, 0.25 * cm))
    v, vs = r["varsh"], r["varshesh"]
    sr = v.solar_return_datetime
    mh = house_of(v.lagna_sign, r["muntha_sign"])
    rows = [["Factor", "Value", "Meaning"],
            ["Varsh Pravesh", _cell(f"{sr.strftime('%d %b %Y, %H:%M:%S')} ({'day' if r['day'] else 'night'} return)"),
             _cell("Moment of the solar return; day/night decides several formulas.")],
            ["Varsh Lagna", _cell(f"{SIGN_NAMES[v.lagna_sign]} {_dms(v.lagna_degree % 30)} — lord {SIGN_LORD[v.lagna_sign]}"),
             _cell("Rising sign of the year.")],
            ["Muntha", _cell(f"{SIGN_NAMES[r['muntha_sign']]}, house {mh}"),
             _cell("Progressed Lagna of the year — no Varshaphal without it.")],
            ["Munthesh", _cell(f"{r['munthesh']}, house {house_of(v.lagna_sign, v.planets[r['munthesh']].sign)}"),
             _cell("Lord of the Muntha sign — activated for the year.")],
            ["Varshesh", _cell(f"{vs['varshesh']}, VB {r['bala'][vs['varshesh']]['VB']:.2f}"),
             _cell("Lord of the Year (the 'third Lagna') — the king of the Varshaphal.")]]
    story.append(_table(rows, [3.2 * cm, 6.0 * cm, 8.8 * cm]))

    key = _findings(r, ("Muntha", "Munthesh")) + [f for f in r["findings"] if f["topic"] == "Varshesh"][:1]
    story.append(p("Key Readings", "TVH2"))
    for f in key:
        story += _finding_card(f)

    pos = [f for f in r["findings"] if f["topic"] in INDICATION_TOPICS and f["tone"] == "positive"]
    neg = [f for f in r["findings"] if f["topic"] in INDICATION_TOPICS and f["tone"] in ("negative", "caution")]
    story.append(p("Highlights", "TVH2"))
    story.append(card_row([("Favourable indications", str(len(pos))), ("Cautions", str(len(neg))),
                           ("Tajik yogas formed", str(len(r["yogas"]["generic"]) + sum(len(h["yogas"]) for h in r["yogas"]["houses"].values())))]))
    story.append(Spacer(1, 0.3 * cm))
    if pos:
        story.append(p("<b>Supportive themes:</b> " + _esc("; ".join(sorted({f['topic'] for f in pos}))) + ".", "TVBody"))
    if neg:
        story.append(p("<b>Areas needing care:</b> " + _esc("; ".join(sorted({f['topic'] for f in neg}))) + ".", "TVBody"))
    return story


def _chart_section(title, intro, chart, include_houses):
    story = h1(title)
    story.append(p(intro))
    by_sign = _planets_by_sign(chart)
    retro = {n: pl.retro for n, pl in chart.planets.items()}
    north = north_indian_chart(chart.lagna_sign, by_sign, retro)
    south = south_indian_chart(chart.lagna_sign, by_sign, retro)
    diagrams = Table([[p("North Indian Style", "TVH2"), p("South Indian Style", "TVH2")], [north, south]],
                     colWidths=[north.width + 0.5 * cm, south.width + 0.5 * cm])
    diagrams.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.append(diagrams)
    story.append(p("Numbers are rashis (1 = Aries &hellip; 12 = Pisces); Su Mo Ma Me Ju Ve Sa Ra Ke, (R) = retrograde. "
                   "&ldquo;Asc&rdquo; / the corner diagonal marks the Lagna.", "TVNote"))
    rows = [["Planet", "Sign", "Degree", "House", "Dignity", "Motion"],
            ["Lagna", SIGN_NAMES[chart.lagna_sign], _dms(chart.lagna_degree % 30), "1", "—", "—"]]
    for name in ALL_PLANETS:
        pl = chart.planets[name]
        state = ("Retrograde" if pl.retro else "Direct") + (", combust" if name in PLANETS7 and is_combust(chart, name) else "")
        rows.append([name, SIGN_NAMES[pl.sign], _dms(pl.degree), str(house_of(chart.lagna_sign, pl.sign)),
                     dignity_label(chart, name) or "—", state])
    story.append(KeepTogether([p("Planetary Positions", "TVH2"),
                               _table(rows, [2.3 * cm, 2.7 * cm, 2.6 * cm, 1.6 * cm, 3.8 * cm, 5.0 * cm])]))
    if include_houses:
        rows = [["House", "Sign", "Lord", "Planets", "Signifies"]]
        for h in range(1, 13):
            s = ((chart.lagna_sign + h - 2) % 12) + 1
            rows.append([str(h), SIGN_NAMES[s], SIGN_LORD[s], ", ".join(by_sign.get(s, [])) or "—", _cell(HOUSE_TOPICS[h])])
        story.append(KeepTogether([p("Houses (Whole Sign)", "TVH2"),
                                   _table(rows, [1.4 * cm, 2.6 * cm, 2.4 * cm, 4.0 * cm, 7.6 * cm])]))
    return story


def _strength_row(rank, name, pill_text, tone, fraction, value_text, detail=None):
    name_cell = flush_row([p(f"#{rank} &nbsp; <b>{name}</b>"), tone_pill(pill_text, tone)], [2.9 * cm, 4.3 * cm], valign="MIDDLE")
    row = flush_row([name_cell, progress_bar(fraction, 6.6 * cm), p(value_text, "TVCardValue")],
                    [7.4 * cm, 7.2 * cm, 3.4 * cm], valign="MIDDLE")
    out = [row]
    if detail:
        out.append(Paragraph(detail, STYLES["TVBullet2"]))
    out.append(Spacer(1, 0.22 * cm))
    return out


def _strength(r):
    story = h1("Planet Strength")
    story.append(p("Planets are judged by Panch-Vargiya Bala (&ldquo;very important&rdquo;) and Harsha Bala. "
                   "In Tajik, Shadbala does not work; slow planets are counted as pain-giving and give good results "
                   "only when they turn direct and slow."))
    story.append(p("Panch-Vargiya Bala", "TVH2Teal"))
    story.append(p("Kshetra + Uchcha + Hudda + Drekkana + Navamsa = Z; Z &divide; 4 = Viswa Bala (VB). "
                   "VB above 15 Prakrami, 10&ndash;15 Poorna Bali, 5&ndash;10 Madhyam Bali, 0&ndash;5 Nirbali.", "TVNote"))
    ranked = sorted(r["bala"].items(), key=lambda kv: kv[1]["VB"], reverse=True)
    for i, (name, b) in enumerate(ranked, 1):
        lo = b["lords"]
        detail = (f"Kshetra {b['kshetra']:.2f} ({lo['kshetra']}) &middot; Uchcha {b['uchcha']:.2f} &middot; "
                  f"Hudda {b['hudda']:.2f} ({lo['hudda']}) &middot; Drekkana {b['drekkana']:.2f} ({lo['drekkana']}) "
                  f"&middot; Navamsa {b['navamsa']:.2f} ({lo['navamsa']})")
        story += _strength_row(i, name, b["band"], BAND_TONE[b["band"]], b["VB"] / 20, f"{b['VB']:.2f}", detail)

    story.append(PageBreak())
    story.append(p("Harsha Bala", "TVH2Teal"))
    story.append(p("Four factors of 5 points each &mdash; position, placement (moolatrikona / own sign), gender "
                   "and day/night (day returns strengthen male planets, night returns female planets). "
                   "0 Nirbal &middot; 5 Weak &middot; 10 Moderate &middot; 15+ Poorna Bali; a full 20 is practically never reached.", "TVNote"))
    ranked = sorted(r["harsha"].items(), key=lambda kv: kv[1]["score"], reverse=True)
    for i, (name, h) in enumerate(ranked, 1):
        f = h["factors"]
        detail = "Points from: " + (", ".join(lbl for k, lbl in (("position", "position"), ("placement", "placement"),
                                                               ("gender", "gender"), ("din_ratri", "day/night")) if f[k]) or "none")
        story += _strength_row(i, name, h["label"], HARSHA_TONE[h["label"]], h["score"] / 20, f"{h['score']} / 20", detail)
    return story


def _lord_of_year(r):
    vs, v = r["varshesh"], r["varsh"]
    story = h1("Lord of the Year")
    story.append(p("The Varshesh is chosen only from five office-bearers. It must be the strongest by Panch-Vargiya "
                   "Bala, must aspect the Varsh Lagna (not sit 2nd, 6th, 8th or 12th from it) and needs Viswa Bala of "
                   "at least 5. The Moon normally never becomes Lord of the Year; if no office-bearer qualifies, the "
                   "Munthesh takes the office."))
    story.append(Spacer(1, 0.2 * cm))
    rows = [["Office", "Planet", "Viswa Bala", "House", "Aspects Lagna", "Qualifies"]]
    style = table_style()
    for i, office in enumerate(["Birth-chart Lagnesh", "Varsh Lagnesh", "Munthesh", "Tri-Rashi Pati", "Din-Ratri Pati"], 1):
        pl = vs["holders"][office]
        c = vs["candidates"][pl]
        rows.append([office, pl, f"{c['vb']:.2f}", str(c["house"]), "Yes" if c["aspects_lagna"] else "No (2/6/8/12)",
                     "Yes" if c["qualified"] else ("No — VB < 5" if c["aspects_lagna"] else "No")])
        if c.get("selected"):
            style.add("BACKGROUND", (0, i), (-1, i), colors.HexColor("#DCEEEA"))
            style.add("FONTNAME", (0, i), (-1, i), "Helvetica-Bold")
    story.append(_table(rows, [3.8 * cm, 2.4 * cm, 2.4 * cm, 1.8 * cm, 3.6 * cm, 4.0 * cm], style))
    story.append(p(f"Tri-Rashi Pati is read from the Varsh Lagna ({SIGN_NAMES[v.lagna_sign]}) for a "
                   f"{'day' if vs['day'] else 'night'} return; Din-Ratri Pati is the lord of the "
                   f"{'Sun' if vs['day'] else 'Moon'}'s sign.", "TVNote"))
    head = flush_row([p(f"<b>Varshesh: {vs['varshesh']}</b>"), tone_pill("Lord of the Year", "excellent")],
                     [CONTENT_WIDTH - 4.4 * cm, 2.6 * cm], valign="MIDDLE")
    story.append(Spacer(1, 0.2 * cm))
    story.append(accent_card(TEAL, [head, Spacer(1, 3), p(_esc(vs["reason"]))], colors.HexColor("#DCEEEA")))
    story.append(Spacer(1, 0.3 * cm))
    for f in [f for f in r["findings"] if f["topic"] == "Varshesh"]:
        story += _finding_card(f)
    return story


def _muntha(r):
    story = h1("Muntha &amp; Munthesh")
    v = r["varsh"]
    years = r["year"] - int(r["birth"]["date"][:4])
    story.append(p(f"Muntha is the progressed Lagna for the year: completed years ({years}) plus one, divided by 12 &mdash; "
                   f"the remainder counted from the natal Lagna ({SIGN_NAMES[r['natal'].lagna_sign]}) gives "
                   f"<b>{SIGN_NAMES[r['muntha_sign']]}</b>, which falls in house "
                   f"{house_of(v.lagna_sign, r['muntha_sign'])} of the Varsh chart. Its lord, the Munthesh "
                   f"(<b>{r['munthesh']}</b>), is activated for the whole year."))
    story.append(Spacer(1, 0.2 * cm))
    for f in _findings(r, ("Muntha", "Munthesh")):
        story += _finding_card(f)
    return story


def _aspects(r):
    story = h1("Tajik Aspects")
    story.append(p("In Tajik, aspects fall on planets: 5/9 open friendly and 3/11 hidden friendly (both auspicious), "
                   "1/7 open inimical and 4/10 hidden inimical; 2/12 and 6/8 form no aspect. An aspect counts only when "
                   "the degree gap is within the deeptansh &mdash; (orb 1 + orb 2) &divide; 2, with orbs Sun 15, Moon 12, "
                   "Mars 8, Mercury 7, Jupiter 9, Venus 7, Saturn 9."))
    story.append(Spacer(1, 0.2 * cm))
    if not r["aspects"]:
        story.append(p("No aspect falls within deeptansh in this year's chart."))
        return story
    rows = [["Planets", "Aspect", "Degree gap", "Deeptansh"]]
    style = table_style()
    for i, a in enumerate(sorted(r["aspects"], key=lambda x: x["degree_diff"]), 1):
        rows.append([_cell(f"{a['p1']} – {a['p2']}"), CATEGORY_LABEL[a["category"]], f"{a['degree_diff']:.2f}°",
                     f"{a['deeptansh_limit']:.1f}°"])
        style.add("TEXTCOLOR", (1, i), (1, i), TEAL if a["category"] in FRIENDLY else ENEMY)
        style.add("FONTNAME", (1, i), (1, i), "Helvetica-Bold")
    story.append(_table(rows, [5.0 * cm, 5.0 * cm, 4.0 * cm, 4.0 * cm], style))
    return story


def _yoga_card(y, start):
    tone = "strong" if y["nature"] == "supportive" else "weak"
    name_pill = pill(_esc(y["name"]), colors.white, TEAL, TEAL)
    nat = tone_pill("Supportive" if y["nature"] == "supportive" else "Challenging", tone)
    head = flush_row([name_pill, "", nat], [name_pill._colWidths[0], 0.3 * cm, nat._colWidths[0]], valign="MIDDLE")
    body = [head, Spacer(1, 4), p(_esc(y["text"]))]
    if y.get("days") is not None and start is not None:
        when = start + _dt.timedelta(days=y["days"])
        body.append(p(f"Timing: degree gap &times; 12 = {y['days']:.0f} days &rarr; around {when.strftime('%d %b %Y')}.", "TVNote"))
    if y.get("rahu_ketu"):
        body.append(p(_esc(y["rahu_ketu"]), "TVNote"))
    return [accent_card(TONE_ACCENT[tone], body), Spacer(1, 0.2 * cm)]


def _yogas(r):
    story = h1("Tajik Yogas")
    story.append(p("Tajik uses only 16 yogas, built from four components: the speed of planets (Moon, Mercury, Venus, "
                   "Sun, Mars, Jupiter, Saturn), Tajik aspects, deeptansh and placement. Most are judged between the "
                   "Lagnesh and the Karesh &mdash; the lord of the house whose matter is being judged."))
    start = r["varsh"].solar_return_datetime
    story.append(p("Yogas in the Annual Chart", "TVH2"))
    if r["yogas"]["generic"]:
        for y in r["yogas"]["generic"]:
            story += _yoga_card(y, start)
    else:
        story.append(p("No general Tajik yoga is formed this year."))

    story.append(p("Lagnesh with the House Lords", "TVH2"))
    L = SIGN_LORD[r["varsh"].lagna_sign]
    story.append(p(f"Yogas between the Varsh Lagnesh ({L}) and each house lord show which matters are promoted or blocked.", "TVNote"))
    rows = [["House", "Matter", "Karesh", "Yogas formed with the Lagnesh"]]
    for h, hk in r["yogas"]["houses"].items():
        names = ", ".join(OrderedDict.fromkeys(y["name"] for y in hk["yogas"])) or ("— (Lagnesh rules this house too)" if hk["karesh"] == L else "—")
        rows.append([str(h), _cell(hk["topic"]), hk["karesh"], _cell(names)])
    story.append(_table(rows, [1.4 * cm, 6.2 * cm, 2.4 * cm, 8.0 * cm]))
    detail = [y for hk in r["yogas"]["houses"].values() for y in hk["yogas"]]
    if detail:
        story.append(Spacer(1, 0.3 * cm))
        for y in detail:
            story += _yoga_card(y, start)
    return story


def _sahams(r):
    story = h1("Sahams")
    story.append(p("Sahams are the most sensitive points of the chart: Saham = A &minus; B + C, with separate day and "
                   "night formulas; one sign is added when C does not fall between B and A. A saham gives results when "
                   "both the saham and its lord are strong &mdash; and only if it is also strong in the birth chart. "
                   "Negative sahams (Roga, Shatru, Mrityu) are better weak."))
    story.append(Spacer(1, 0.2 * cm))
    rows = [["Saham", "Position", "Lord", "Varsh", "Natal", "Governs"]]
    style = table_style()
    for i, (k, s) in enumerate(r["sahams"].items(), 1):
        info = r["saham_info"][k]
        rows.append([k, f"{s['sign_name']} {s['deg']}°{s['min']:02d}'", info["lord"], info["strength"].title(),
                     (info["natal_strength"] or "—").title(), _cell(SAHAM_MEANING.get(k, ""))])
        col = TEAL if info["strength"] == "strong" else ENEMY if info["strength"] == "weak" else INK
        if info["negative"]:
            col = ENEMY if info["strength"] == "strong" else TEAL if info["strength"] == "weak" else INK
        style.add("TEXTCOLOR", (3, i), (3, i), col)
        style.add("FONTNAME", (3, i), (3, i), "Helvetica-Bold")
    story.append(_table(rows, [2.5 * cm, 3.2 * cm, 2.1 * cm, 1.9 * cm, 1.9 * cm, 6.4 * cm], style))

    story.append(p("Activation Windows", "TVH2"))
    story.append(p("Gap between the saham and its lord (larger minus smaller) &times; 0.9 to &times; 1.1 gives the window in "
                   "days from the Varsh Pravesh. Only sahams whose lord is strong in the annual chart are expected to deliver.", "TVNote"))
    start = r["varsh"].solar_return_datetime
    for k, info in sorted(r["saham_info"].items(), key=lambda kv: kv[1]["window_days"][0]):
        d0, d1 = info["window_days"]
        a, b = start + _dt.timedelta(days=d0), start + _dt.timedelta(days=d1)
        tone = SAHAM_TONE[info["strength"]]
        label = info["strength"].title() + (" (negative saham)" if info["negative"] else "")
        head = flush_row([p(f"<b>{k} Saham</b> &nbsp;&middot;&nbsp; {a.strftime('%d %b %Y')} &ndash; {b.strftime('%d %b %Y')}"),
                          tone_pill(label, tone)], [CONTENT_WIDTH - 5.6 * cm, 3.8 * cm], valign="MIDDLE")
        notes = info["plus"] + info["minus"]
        body = [head]
        if notes:
            body.append(p(_esc(f"Lord {info['lord']}: " + "; ".join(notes) + "."), "TVNote"))
        story.append(accent_card(TONE_ACCENT[tone], body, TONE_TINT[tone] if info["gives_result"] else None))
        story.append(Spacer(1, 0.15 * cm))
    return story


def _indications(r):
    story = h1("Annual Indications")
    story.append(p("Indications from the notes' list of important combinations, checked one by one against this year's "
                   "chart. Only the combinations actually present are shown."))
    present = [t for t in INDICATION_TOPICS if _findings(r, (t,))]
    quiet = [t for t in INDICATION_TOPICS if t not in present]
    if quiet:
        story.append(p("No listed combination is formed this year for: " + ", ".join(quiet) + ".", "TVNote"))
    if not present:
        story.append(p("None of the listed combinations is formed this year."))
    for topic in present:
        story += _heading_with_cards(topic, _findings(r, (topic,)))
    return story


def _checks(r):
    story = h1("Year Checks &amp; the Moon")
    story.append(p("The notes' step-by-step case-study checks, and the Moon's contacts in the annual chart &mdash; first "
                   "see how afflicted the Moon and the Lagna are, then read each planet the Moon is linked with."))
    for topic in ("Year checks", "Moon"):
        fs = _findings(r, (topic,))
        if fs:
            story += _heading_with_cards("Case-study checks" if topic == "Year checks" else "Moon", fs)
    return story


def _remedies_and_scope(r):
    story = h1("Remedies &amp; Scope")
    remedy = [f for f in r["findings"] if "daan" in f["text"]]
    story.append(p("Remedies", "TVH2"))
    if remedy:
        story.append(p(f"The notes prescribe charity (daan) of the Munthesh, <b>{r['munthesh']}</b>, when the Muntha or "
                       f"Munthesh is unfavourable &mdash; as it is this year."))
    else:
        story.append(p("The Muntha and Munthesh are favourably placed &mdash; the notes prescribe no remedy for this year."))
    story.append(p("What this report covers", "TVH2"))
    story.append(p("Everything in this report follows the Tajik Varshaphal class notes: Varsh Pravesh, Muntha and "
                   "Munthesh, Panch-Vargiya and Harsha Bala, the Lord of the Year, Tajik aspects with deeptansh, the 16 "
                   "Tajik yogas with timing, Sahams with strength and timing, and the notes' list of important indications."))
    story.append(p("Not yet included: Mudda dasha, the Tri-pati Adi Chakra, Ashtakavarga comparison, transits over the "
                   "annual chart, monthly charts, and rules that depend on the running Mahadasha/Antardasha.", "TVNote"))
    body = [p("<b>About this report</b>"),
            p("Planetary positions are calculated with the Swiss Ephemeris (Lahiri ayanamsa) for the exact moment of "
              "the solar return. Astrology is a tool for guidance and self-reflection; the annual chart shows nothing "
              "the birth chart does not promise. Please make important decisions with your own judgment and "
              "appropriate professional advice.", "TVNote")]
    box = Table([[body]], colWidths=[CONTENT_WIDTH])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CREAM), ("BOX", (0, 0), (-1, -1), 0.8, CREAM_BORDER),
                             ("ROUNDEDCORNERS", [8, 8, 8, 8]), ("TOPPADDING", (0, 0), (-1, -1), 10),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LEFTPADDING", (0, 0), (-1, -1), 12),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 12)]))
    story += [Spacer(1, 0.5 * cm), box]
    return story


# ── main ──────────────────────────────────────────────────────────────────
def export_pdf(filename: str, report: dict) -> str:
    doc = ReportDocTemplate(filename, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=1.5 * cm,
                            rightMargin=1.5 * cm, title=f"Tajik Varshaphal Report {report['year']} - {report['client_name']}",
                            subject="Tajik Varshaphal (annual solar return)")
    story: list = []
    for part in (_cover(report), _toc(), _glance(report),
                 _chart_section(f"Varsh Chart {report['year']}",
                                "The annual (solar-return) chart. Houses are counted from the Varsh Lagna and drive the "
                                "readings in this report.", report["varsh"], True),
                 _chart_section("Natal Chart", "Your birth chart, for reference &mdash; the Muntha progresses from its "
                                "Lagna and the annual chart is always read against it.", report["natal"], False),
                 _strength(report), _lord_of_year(report), _muntha(report)):
        story += part
        story.append(PageBreak())
    story += _aspects(report)
    story.append(Spacer(1, 0.4 * cm))
    for part in (_yogas(report), _sahams(report), _indications(report), _checks(report)):
        story += part
        story.append(PageBreak())
    story += _remedies_and_scope(report)

    decorate = make_page_decorator("Tajik Varshaphal Report")
    doc.multiBuild(story, onFirstPage=decorate, onLaterPages=decorate)
    print(f"PDF successfully saved to {filename}")
    return filename
