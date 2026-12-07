"""PDF and CSV portfolio report generation and archival services."""

import csv
from datetime import date, datetime, timedelta
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from typing import Optional, Tuple

from django.conf import settings
from django.utils.text import slugify
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from analytics.recommendations import DISCLAIMER
from portfolio.bridge import PortfolioAnalyticsBridge
from portfolio.models import FinancialReport, Income, Portfolio


PERIOD_CHOICES = (
    ("ytd", f"Year to Date (YTD {date.today().year})"),
    ("12m", "Last 12 Months"),
    ("all", "All-Time History"),
)
VALID_PERIODS = {k for k, _ in PERIOD_CHOICES}


def get_reports_root() -> Path:
    """Return directory where generated report artifacts are archived."""
    root = getattr(settings, "REPORTS_EXPORT_DIR", None)
    path = Path(root) if root else Path(settings.BASE_DIR) / "exports" / "reports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_period_bounds(period: str) -> Tuple[str, str, Optional[date]]:
    """Normalize period key and return (key, human_label, start_date)."""
    key = (period or "all").lower()
    if key not in VALID_PERIODS:
        key = "all"
    today = date.today()
    if key == "ytd":
        return key, f"Year to Date (YTD {today.year})", date(today.year, 1, 1)
    if key == "12m":
        return key, "Last 12 Months", today - timedelta(days=365)
    return "all", "All-Time History", None


def _fmt_money(amount: Decimal, currency: str = "PKR") -> str:
    return f"{currency} {amount:,.2f}"


def _fmt_pct(ratio: Decimal) -> str:
    pct = (ratio * Decimal("100")).quantize(Decimal("0.1"))
    return f"{pct}%"


def build_report_data(portfolio: Portfolio, period: str = "all") -> dict:
    """Gather analytics, holdings, period income, and alerts for reporting."""
    period_key, period_label, start_date = get_period_bounds(period)
    analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)

    incomes_qs = Income.objects.filter(asset__portfolio=portfolio)
    if start_date is not None:
        incomes_qs = incomes_qs.filter(received_date__gte=start_date)
    period_income = sum((inc.amount for inc in incomes_qs), Decimal("0.00"))

    return {
        "portfolio": portfolio,
        "period_key": period_key,
        "period_label": period_label,
        "generated_at": datetime.now(),
        "analytics_p": analytics_p,
        "score_result": score_result,
        "alerts": alerts,
        "asset_cards": asset_cards,
        "period_income": period_income,
        "total_value": analytics_p.total_value(),
        "total_cost": analytics_p.total_cost_basis(),
        "total_gain": analytics_p.total_gain(),
    }


def build_csv_report(portfolio: Portfolio, period: str = "all") -> bytes:
    """Generate a structured UTF-8 CSV financial statement."""
    data = build_report_data(portfolio, period=period)
    sr = data["score_result"]
    currency = portfolio.base_currency

    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["WealthWatch Terminal - Portfolio Financial Report"])
    writer.writerow(["Portfolio Name", portfolio.name])
    writer.writerow(["Base Currency", currency])
    writer.writerow(["Reporting Period", data["period_label"]])
    writer.writerow(["Generated At", data["generated_at"].strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow([])

    writer.writerow(["Executive Summary"])
    writer.writerow(["Total Portfolio Value", str(data["total_value"])])
    writer.writerow(["Total Cost Basis", str(data["total_cost"])])
    writer.writerow(["Unrealized Gain/Loss", str(data["total_gain"])])
    writer.writerow(["Period Income", str(data["period_income"])])
    writer.writerow(["Asset Health Score", str(sr.total_score), sr.band])
    writer.writerow(["HHI Concentration", str(sr.hhi)])
    writer.writerow(["Largest Holding Share", _fmt_pct(sr.largest_holding_share)])
    writer.writerow(["Liquid Share", _fmt_pct(sr.liquid_share)])
    writer.writerow([])

    writer.writerow(["6-Indicator Health Breakdown"])
    writer.writerow(["Indicator", "Score (0-100)"])
    writer.writerow(["Profitability", str(sr.profitability_score)])
    writer.writerow(["Diversification", str(sr.diversification_score)])
    writer.writerow(["Liquidity", str(sr.liquidity_score)])
    writer.writerow(["Risk", str(sr.risk_score)])
    writer.writerow(["Growth", str(sr.growth_score)])
    writer.writerow(["Income", str(sr.income_score)])
    writer.writerow([])

    writer.writerow(["Asset Holdings"])
    writer.writerow(["Name", "Category", "Is Liquid", f"Cost Basis ({currency})", f"Current Value ({currency})", f"Gain/Loss ({currency})", "Health Status"])
    for ac in data["asset_cards"]:
        writer.writerow([
            ac["name"],
            ac["category"],
            "Yes" if ac["is_liquid"] else "No",
            str(ac["cost_basis"]),
            str(ac["current_value"]),
            str(ac["gain"]),
            ac["status"],
        ])

    if data["alerts"]:
        writer.writerow([])
        writer.writerow(["Recommendations & Alerts"])
        writer.writerow(["Severity", "Title", "Message", "Recommendation"])
        for alert in data["alerts"]:
            writer.writerow([alert.severity.upper(), alert.title, alert.message, alert.recommendation])

    writer.writerow([])
    writer.writerow([DISCLAIMER])
    return buf.getvalue().encode("utf-8-sig")


def _draw_page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(16 * mm, 12 * mm, "WealthWatch Terminal — Quantitative Asset Health Management")
    canvas.drawRightString(A4[0] - 16 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(portfolio: Portfolio, period: str = "all") -> bytes:
    """Generate an executive PDF portfolio statement using ReportLab."""
    data = build_report_data(portfolio, period=period)
    sr = data["score_result"]
    currency = portfolio.base_currency

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=20 * mm,
        title=f"{portfolio.name} - Financial Statement",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "WWTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "WWSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "WWSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=colors.HexColor("#1E40AF"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "WWBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )
    small_muted = ParagraphStyle(
        "WWMuted",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#64748B"),
    )

    elements = [
        Paragraph("WealthWatch Executive Portfolio Statement", title_style),
        Paragraph(
            f"<b>Portfolio:</b> {portfolio.name} &nbsp;|&nbsp; "
            f"<b>Base Currency:</b> {currency} &nbsp;|&nbsp; "
            f"<b>Period:</b> {data['period_label']} &nbsp;|&nbsp; "
            f"<b>Generated:</b> {data['generated_at'].strftime('%Y-%m-%d %H:%M')}",
            subtitle_style,
        ),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CBD5E1"), spaceAfter=10),
    ]

    # Executive Summary Table
    elements.append(Paragraph("Executive Summary", section_style))
    summary_rows = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Total Portfolio Value",
            _fmt_money(data["total_value"], currency),
            "Asset Health Score",
            f"{sr.total_score}/100 ({sr.band})",
        ],
        [
            "Total Cost Basis",
            _fmt_money(data["total_cost"], currency),
            "HHI Concentration",
            str(sr.hhi),
        ],
        [
            "Unrealized Gain / Loss",
            _fmt_money(data["total_gain"], currency),
            "Liquid Share",
            _fmt_pct(sr.liquid_share),
        ],
        [
            "Period Income",
            _fmt_money(data["period_income"], currency),
            "Largest Holding Share",
            _fmt_pct(sr.largest_holding_share),
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[42 * mm, 47 * mm, 42 * mm, 47 * mm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ]))
    elements.append(summary_table)

    # 6-Indicator Breakdown
    elements.append(Paragraph("6-Indicator Health Breakdown", section_style))
    score_rows = [
        ["Dimension", "Score", "Dimension", "Score"],
        ["Profitability (25%)", f"{sr.profitability_score}/100", "Risk (15%)", f"{sr.risk_score}/100"],
        ["Diversification (20%)", f"{sr.diversification_score}/100", "Growth (15%)", f"{sr.growth_score}/100"],
        ["Liquidity (15%)", f"{sr.liquidity_score}/100", "Income (10%)", f"{sr.income_score}/100"],
    ]
    score_table = Table(score_rows, colWidths=[48 * mm, 41 * mm, 48 * mm, 41 * mm])
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E40AF")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    elements.append(score_table)

    # Holdings Table
    elements.append(Paragraph("Asset Holdings", section_style))
    if data["asset_cards"]:
        holdings_rows = [["Asset", "Category", "Liquid", f"Cost ({currency})", f"Value ({currency})", f"Gain ({currency})", "Status"]]
        for ac in data["asset_cards"]:
            holdings_rows.append([
                Paragraph(ac["name"], body_style),
                ac["category"].replace("_", " ").title(),
                "Yes" if ac["is_liquid"] else "No",
                f"{ac['cost_basis']:,.2f}",
                f"{ac['current_value']:,.2f}",
                f"{ac['gain']:,.2f}",
                ac["status"],
            ])
        holdings_table = Table(holdings_rows, colWidths=[40 * mm, 26 * mm, 14 * mm, 26 * mm, 28 * mm, 26 * mm, 18 * mm], repeatRows=1)
        holdings_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (3, 1), (5, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(holdings_table)
    else:
        elements.append(Paragraph("No assets currently recorded in this portfolio.", body_style))

    # Recommendations & Alerts
    if data["alerts"]:
        elements.append(Paragraph("Decision-Support Alerts & Recommendations", section_style))
        for idx, alert in enumerate(data["alerts"], start=1):
            elements.append(
                Paragraph(
                    f"<b>{idx}. [{alert.severity.upper()}] {alert.title}:</b> "
                    f"{alert.message} <i>Recommendation:</i> {alert.recommendation}",
                    body_style,
                )
            )
            elements.append(Spacer(1, 4))

    elements.append(Spacer(1, 10))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceAfter=6))
    elements.append(Paragraph(DISCLAIMER, small_muted))

    doc.build(elements, onFirstPage=_draw_page_footer, onLaterPages=_draw_page_footer)
    return buf.getvalue()


def _content_type_for(report_type: str) -> str:
    return "application/pdf" if report_type == "pdf" else "text/csv; charset=utf-8"


def _download_filename(portfolio: Portfolio, report_type: str, timestamp: datetime) -> str:
    slug = slugify(portfolio.name) or "portfolio"
    return f"{slug}_report_{timestamp.strftime('%Y%m%d_%H%M%S')}.{report_type}"


def generate_and_archive_report(
    portfolio: Portfolio,
    report_type: str = "pdf",
    period: str = "all",
) -> Tuple[FinancialReport, bytes, str, str]:
    """Generate a PDF or CSV report, save it under exports/reports, and archive in DB."""
    fmt = (report_type or "pdf").lower()
    if fmt not in ("pdf", "csv"):
        raise ValueError("Unsupported report type. Must be 'pdf' or 'csv'.")

    period_key, period_label, _ = get_period_bounds(period)
    now = datetime.now()
    payload = build_pdf_report(portfolio, period=period_key) if fmt == "pdf" else build_csv_report(portfolio, period=period_key)

    filename = _download_filename(portfolio, fmt, now)
    rel_dir = Path(str(portfolio.user_id))
    target_dir = get_reports_root() / rel_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / filename
    target_path.write_bytes(payload)

    rel_path = (rel_dir / filename).as_posix()
    title = f"{portfolio.name} - {period_label} ({now.strftime('%Y-%m-%d %H:%M')})"
    report = FinancialReport.objects.create(
        portfolio=portfolio,
        report_type=fmt,
        title=title,
        file_path=rel_path,
    )
    return report, payload, _content_type_for(fmt), filename


def get_report_file_bytes(report: FinancialReport) -> Tuple[bytes, str, str]:
    """Return (bytes, content_type, filename) for an archived report."""
    fmt = report.report_type if report.report_type in ("pdf", "csv") else "pdf"
    content_type = _content_type_for(fmt)

    if report.file_path:
        reports_root = get_reports_root().resolve()
        candidate = (reports_root / report.file_path).resolve()
        if str(candidate).startswith(str(reports_root)) and candidate.is_file():
            return candidate.read_bytes(), content_type, candidate.name

    # Fallback regeneration if archived file is missing from disk
    payload = build_pdf_report(report.portfolio) if fmt == "pdf" else build_csv_report(report.portfolio)
    filename = _download_filename(report.portfolio, fmt, report.generated_at)
    return payload, content_type, filename


def delete_archived_report(report: FinancialReport) -> None:
    """Remove archived file on disk (if present) and delete DB record."""
    if report.file_path:
        reports_root = get_reports_root().resolve()
        candidate = (reports_root / report.file_path).resolve()
        if str(candidate).startswith(str(reports_root)) and candidate.is_file():
            candidate.unlink(missing_ok=True)
    report.delete()
