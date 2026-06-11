import os
from io import BytesIO
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, Image, HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors

from helpers import get_ai_analysis, generate_chart, _ask_groq_chart_selection

C = {
    "dark":     colors.HexColor("#0D1B2A"),
    "blue":     colors.HexColor("#1B6CA8"),
    "sky":      colors.HexColor("#3AAFDA"),
    "green":    colors.HexColor("#1E8449"),
    "green_bg": colors.HexColor("#D5F5E3"),
    "red":      colors.HexColor("#C0392B"),
    "red_bg":   colors.HexColor("#FADBD8"),
    "tip":      colors.HexColor("#6C3483"),
    "tip_bg":   colors.HexColor("#E8DAEF"),
    "solve":    colors.HexColor("#784212"),
    "solve_bg": colors.HexColor("#FDEBD0"),
    "row_alt":  colors.HexColor("#EBF5FB"),
    "border":   colors.HexColor("#AED6F1"),
    "muted":    colors.HexColor("#7F8C8D"),
    "body":     colors.HexColor("#2C3E50"),
    "white":    colors.white,
    "accent":   colors.HexColor("#7C3AED"),
    "cream":    colors.HexColor("#FFF8F0"),   # ← page background
}
W = 515


# ── Cream background on every page ────────────────────────────────

def _cream_bg(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(C["cream"])
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.restoreState()


# ── Style helpers ──────────────────────────────────────────────────

def _styles() -> dict:
    base = getSampleStyleSheet()

    def ps(name, **kw):
        return ParagraphStyle(name, parent=base["Normal"], **kw)

    return {
        "h2":    ps("h2",   fontSize=12, fontName="Helvetica-Bold",
                            textColor=C["dark"], spaceBefore=10, spaceAfter=4),
        "body":  ps("body", fontSize=9.5, textColor=C["body"], spaceAfter=3),
        "sql":   ps("sql",  fontSize=8.5, fontName="Courier", textColor=C["dark"],
                            backColor=C["row_alt"], leftIndent=8, rightIndent=8, borderPad=5),
        "th":    ps("th",   fontSize=8.5, fontName="Helvetica-Bold",
                            textColor=C["white"], alignment=1),
        "td":    ps("td",   fontSize=8, textColor=C["body"], alignment=1),
        "foot":  ps("foot", fontSize=7.5, textColor=C["muted"], alignment=1),
        "green": ps("grn",  fontSize=9, textColor=C["green"], leftIndent=10),
        "red":   ps("red",  fontSize=9, textColor=C["red"],   leftIndent=10),
        "tip":   ps("tip",  fontSize=9, textColor=C["tip"],   leftIndent=10),
        "solve": ps("solv", fontSize=9, textColor=C["solve"], leftIndent=10),
        "cap":   ps("cap",  fontSize=8.5, textColor=C["muted"], alignment=1, spaceAfter=6),
    }


def _section(title: str, color=None) -> list:
    s = _styles()
    return [
        Paragraph(title, s["h2"]),
        HRFlowable(width="100%", thickness=1.2, color=color or C["blue"]),
        Spacer(1, 5),
    ]


def _card(label: str, items: list, bg, fg, style_key: str) -> list:
    hdr = Table([[label]], colWidths=[W])
    hdr.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("TEXTCOLOR",     (0, 0), (-1, -1), fg),
        ("FONTNAME",      (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
    ]))
    s  = _styles()
    el = [hdr, Spacer(1, 4)]
    for item in items:
        el.append(Paragraph(f"  \u2022  {item}", s[style_key]))
    el.append(Spacer(1, 10))
    return el


def _chart_reasoning_table(specs: list) -> list:
    s = _styles()

    def th(text):
        return Paragraph(f"<b>{text}</b>", ParagraphStyle(
            "cth", fontSize=8.5, fontName="Helvetica-Bold",
            textColor=C["white"], alignment=1
        ))

    td = ParagraphStyle("ctd", fontSize=8, textColor=C["body"], alignment=1)
    tdata = [[th("CHART TYPE"), th("X COLUMN"), th("Y COLUMN"), th("GROQ REASON")]]
    for spec in specs:
        tdata.append([
            Paragraph(spec.get("type", "").upper(), td),
            Paragraph(spec.get("x_col", "—"), td),
            Paragraph(spec.get("y_col", "—"), td),
            Paragraph(spec.get("reason", "—"), td),
        ])

    tbl = Table(tdata, colWidths=[70, 90, 90, W - 250], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0),  C["dark"]),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C["white"], C["row_alt"]]),
        ("GRID",           (0, 0), (-1, -1), 0.3, C["border"]),
        ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",     (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 5),
        ("LINEBELOW",      (0, 0), (-1, 0),  1.5, C["sky"]),
    ]))
    return [tbl, Spacer(1, 16)]


# ── Public API ─────────────────────────────────────────────────────

def generate_pdf(question: str, sql_query: str, results: list) -> BytesIO:
    analysis = get_ai_analysis(results)
    s        = _styles()
    el       = []

    # Header
    hdr = Table([["  📊  AI SQL ANALYTICS REPORT"]], colWidths=[W])
    hdr.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C["dark"]),
        ("TEXTCOLOR",     (0, 0), (-1, -1), C["white"]),
        ("FONTNAME",      (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 18),
        ("TOPPADDING",    (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
    ]))
    meta = Table(
        [[f"  Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}",
          f"Records: {len(results)}  "]],
        colWidths=[W // 2, W // 2]
    )
    meta.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C["blue"]),
        ("TEXTCOLOR",     (0, 0), (-1, -1), C["white"]),
        ("FONTSIZE",      (0, 0), (-1, -1), 8.5),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ALIGN",         (1, 0), (1, 0),   "RIGHT"),
    ]))
    el += [hdr, meta, Spacer(1, 14)]

    if results:
        el += _section("Query Results", C["blue"])
        keys  = list(results[0].keys())
        col_w = W / len(keys)
        tdata = [[Paragraph(f"<b>{k.upper()}</b>", s["th"]) for k in keys]]
        for row in results:
            tdata.append([Paragraph(str(row[k])[:40], s["td"]) for k in keys])
        tbl = Table(tdata, colWidths=[col_w] * len(keys), repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND",     (0, 0), (-1, 0),  C["dark"]),
            ("ALIGN",          (0, 0), (-1, -1), "CENTER"),
            ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",     (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING",  (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C["white"], C["row_alt"]]),
            ("GRID",           (0, 0), (-1, -1), 0.3, C["border"]),
            ("LINEBELOW",      (0, 0), (-1, 0),  1.5, C["sky"]),
        ]))
        el += [tbl, Spacer(1, 18)]

        specs       = _ask_groq_chart_selection(results, keys)
        chart_paths = generate_chart(results, keys)

        if chart_paths:
            el += _section("AI Visualizations", C["sky"])
            for spec, cp in zip(specs, chart_paths):
                if os.path.exists(cp):
                    el += [
                        Image(cp, width=6.5 * inch, height=3.0 * inch),
                        Paragraph(
                            f"<b>{spec.get('type','').upper()}</b> — {spec.get('reason','')}",
                            s["cap"]
                        ),
                        Spacer(1, 12),
                    ]
            el.append(Spacer(1, 6))

        if specs:
            el += _section("Chart Selection", C["accent"])
            el += _chart_reasoning_table(specs)

    else:
        el.append(Paragraph("No results found.", s["body"]))

    el += _section("AI Data Analysis", C["dark"])
    el += _card("✅  BENEFITS (4)",              analysis["benefits"],        C["green_bg"], C["green"], "green")
    el += _card("⚠️  DISADVANTAGES (4)",         analysis["disadvantages"],   C["red_bg"],   C["red"],   "red")
    el += _card("🔧  HOW TO SOLVE (3)",           analysis["suggestions"],     C["solve_bg"], C["solve"], "solve")
    el += _card("💡  EFFICIENCY & DATA TIPS (2)", analysis["efficiency_tips"], C["tip_bg"],   C["tip"],   "tip")

    el += [
        HRFlowable(width="100%", thickness=0.5, color=C["border"]),
        Spacer(1, 5),
        Paragraph("Generated by AI SQL Assistant | Powered by Akash", s["foot"]),
    ]

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
    )
    # ↓ _cream_bg paints the page before content on every page
    doc.build(el, onFirstPage=_cream_bg, onLaterPages=_cream_bg)
    buf.seek(0)
    return buf