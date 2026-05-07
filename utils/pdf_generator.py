"""
PDF Report Generator
Creates a professional-looking PDF due diligence report using reportlab.
"""

from io import BytesIO
from datetime import datetime

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether
    )
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def create_pdf_report(company_data: dict, analysis: dict, risk_data: dict, report: dict) -> bytes:
    """Generate a PDF and return as bytes."""
    if not REPORTLAB_AVAILABLE:
        return b""

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    # ── Color palette ──────────────────────────────────────────────────────
    DARK   = colors.HexColor("#0a0e1a")
    ACCENT = colors.HexColor("#00d4aa")
    BLUE   = colors.HexColor("#3b82f6")
    MUTED  = colors.HexColor("#64748b")
    LIGHT  = colors.HexColor("#e2e8f0")
    RED    = colors.HexColor("#ef4444")
    AMBER  = colors.HexColor("#f59e0b")

    rec = report.get("recommendation", "HOLD")
    REC_COLOR = {"BUY": ACCENT, "HOLD": AMBER, "SELL": RED}.get(rec, AMBER)

    styles = getSampleStyleSheet()

    def style(name, **kwargs):
        return ParagraphStyle(name, parent=styles["Normal"], **kwargs)

    S_TITLE    = style("Title",    fontSize=22, textColor=DARK,  fontName="Helvetica-Bold", spaceAfter=4)
    S_SUBTITLE = style("Sub",      fontSize=10, textColor=MUTED, fontName="Helvetica",      spaceAfter=2)
    S_H2       = style("H2",       fontSize=13, textColor=DARK,  fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=6)
    S_BODY     = style("Body",     fontSize=9,  textColor=colors.HexColor("#334155"), fontName="Helvetica", leading=14, spaceAfter=8)
    S_LABEL    = style("Label",    fontSize=7,  textColor=MUTED, fontName="Helvetica-Bold", spaceAfter=2)
    S_MONO     = style("Mono",     fontSize=9,  fontName="Courier", textColor=DARK)
    S_FOOTER   = style("Footer",   fontSize=7,  textColor=MUTED, fontName="Helvetica", alignment=TA_CENTER)

    name   = company_data.get("company_name", company_data.get("ticker", ""))
    ticker = company_data.get("ticker", "")
    date   = company_data.get("filing_date", "")
    ratios = analysis.get("ratios", {})
    flags  = risk_data.get("flags", [])

    def fmt_usd(val):
        if val is None or val == 0:
            return "N/A"
        if abs(val) >= 1e12:
            return f"${val/1e12:.2f}T"
        if abs(val) >= 1e9:
            return f"${val/1e9:.2f}B"
        if abs(val) >= 1e6:
            return f"${val/1e6:.2f}M"
        return f"${val:,.0f}"

    story = []

    # ── Header block ──────────────────────────────────────────────────────
    header_data = [[
        Paragraph(f"{name}", S_TITLE),
        Paragraph(
            f'<font color="#{REC_COLOR.hexval()[2:]}"><b>{rec}</b></font>',
            ParagraphStyle("Rec", fontSize=18, fontName="Helvetica-Bold", alignment=TA_RIGHT)
        )
    ]]
    header_table = Table(header_data, colWidths=[4.5*inch, 2.5*inch])
    header_table.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "BOTTOM")]))
    story.append(header_table)

    story.append(Paragraph(
        f"{ticker} &nbsp;·&nbsp; {company_data.get('form_type','10-K')} Filing &nbsp;·&nbsp; {date} &nbsp;·&nbsp; Risk: {risk_data.get('overall_risk','N/A')}",
        S_SUBTITLE
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=ACCENT, spaceAfter=12))

    # ── Executive Summary ──────────────────────────────────────────────────
    story.append(Paragraph("Executive Summary", S_H2))
    story.append(Paragraph(report.get("executive_summary", ""), S_BODY))

    # ── Key Metrics table ──────────────────────────────────────────────────
    story.append(Paragraph("Key Financial Metrics", S_H2))

    metrics = [
        ["Metric", "Value", "Metric", "Value"],
        ["Revenue",        fmt_usd(analysis.get("revenue")),
         "Net Income",     fmt_usd(analysis.get("net_income"))],
        ["Revenue Growth", f"{analysis.get('revenue_growth',0):.1f}%",
         "Net Margin",     f"{ratios.get('net_margin',0):.1f}%"],
        ["Gross Margin",   f"{ratios.get('gross_margin',0):.1f}%",
         "Current Ratio",  f"{ratios.get('current_ratio',0):.2f}x"],
        ["Debt/Equity",    f"{ratios.get('debt_to_equity',0):.2f}x",
         "ROE",            f"{ratios.get('roe',0):.1f}%"],
        ["ROA",            f"{ratios.get('roa',0):.1f}%",
         "Total Assets",   fmt_usd(ratios.get("total_assets"))],
    ]

    mt = Table(metrics, colWidths=[2*inch, 1.25*inch, 2*inch, 1.25*inch])
    mt.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), DARK),
        ("TEXTCOLOR",    (0, 0), (-1, 0), LIGHT),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, 0), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
        ("FONTSIZE",     (0, 1), (-1, -1), 9),
        ("FONTNAME",     (1, 1), (1, -1), "Courier"),
        ("FONTNAME",     (3, 1), (3, -1), "Courier"),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("PADDING",      (0, 0), (-1, -1), 6),
    ]))
    story.append(mt)
    story.append(Spacer(1, 12))

    # ── Financial Analysis ─────────────────────────────────────────────────
    story.append(Paragraph("Financial Analysis", S_H2))
    story.append(Paragraph(analysis.get("narrative", ""), S_BODY))

    # ── Risk Flags ────────────────────────────────────────────────────────
    story.append(Paragraph("Risk Assessment", S_H2))

    if flags:
        risk_rows = [["Severity", "Category", "Description"]]
        for f in flags:
            sev = f.get("severity", "medium").upper()
            sev_color = {"HIGH": RED, "MEDIUM": AMBER, "LOW": BLUE}.get(sev, MUTED)
            risk_rows.append([
                Paragraph(f'<font color="#{sev_color.hexval()[2:]}"><b>{sev}</b></font>', S_MONO),
                Paragraph(f.get("category", ""), ParagraphStyle("rb", fontSize=9, fontName="Helvetica-Bold")),
                Paragraph(f.get("description", ""), S_BODY),
            ])

        rt = Table(risk_rows, colWidths=[0.75*inch, 1.5*inch, 4.25*inch])
        rt.setStyle(TableStyle([
            ("BACKGROUND",   (0, 0), (-1, 0), DARK),
            ("TEXTCOLOR",    (0, 0), (-1, 0), LIGHT),
            ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",     (0, 0), (-1, 0), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#fff7ed"), colors.white]),
            ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
            ("PADDING",      (0, 0), (-1, -1), 6),
        ]))
        story.append(rt)
    else:
        story.append(Paragraph("No significant risk flags identified.", S_BODY))

    story.append(Spacer(1, 12))

    # ── Investment Thesis ──────────────────────────────────────────────────
    story.append(Paragraph("Investment Thesis", S_H2))
    story.append(Paragraph(report.get("investment_thesis", ""), S_BODY))

    # ── Strengths & Concerns ──────────────────────────────────────────────
    strengths = report.get("strengths", [])
    concerns  = report.get("concerns",  [])

    sc_data = [
        [Paragraph("✓ Strengths", ParagraphStyle("sh", fontSize=10, fontName="Helvetica-Bold", textColor=colors.HexColor("#059669"))),
         Paragraph("⚠ Concerns",  ParagraphStyle("ch", fontSize=10, fontName="Helvetica-Bold", textColor=RED))],
    ]
    max_rows = max(len(strengths), len(concerns))
    for i in range(max_rows):
        s_text = f"• {strengths[i]}" if i < len(strengths) else ""
        c_text = f"• {concerns[i]}"  if i < len(concerns)  else ""
        sc_data.append([Paragraph(s_text, S_BODY), Paragraph(c_text, S_BODY)])

    sc_t = Table(sc_data, colWidths=[3.25*inch, 3.25*inch])
    sc_t.setStyle(TableStyle([
        ("VALIGN",  (0,0), (-1,-1), "TOP"),
        ("PADDING", (0,0), (-1,-1), 6),
        ("LINEAFTER", (0,0), (0,-1), 1, colors.HexColor("#e2e8f0")),
    ]))
    story.append(sc_t)
    story.append(Spacer(1, 16))

    # ── Analyst Note ──────────────────────────────────────────────────────
    note = report.get("analyst_note", "")
    if note:
        story.append(Paragraph(f"Analyst Note: {note}", S_BODY))

    # ── Footer ────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=MUTED, spaceBefore=20, spaceAfter=6))
    story.append(Paragraph(
        f"FinDue AI · Generated {datetime.now().strftime('%B %d, %Y at %H:%M')} · "
        "Data sourced from SEC EDGAR (public domain) · For educational purposes only · Not financial advice",
        S_FOOTER
    ))

    doc.build(story)
    return buffer.getvalue()
