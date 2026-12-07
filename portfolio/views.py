"""Views for all proposal screens."""

import json
import shutil
from datetime import datetime
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import (
    Portfolio,
    Asset,
    Stock,
    Bond,
    Fund,
    CashAccount,
    Gold,
    RealEstate,
    AssetValuation,
    Income,
    ScoreSetting,
    FinancialReport,
)
from reports.services import (
    PERIOD_CHOICES,
    build_csv_report,
    delete_archived_report,
    generate_and_archive_report,
    get_report_file_bytes,
    get_reports_root,
)
from .bridge import PortfolioAnalyticsBridge
from .forms import (
    StockForm,
    BondForm,
    FundForm,
    CashAccountForm,
    GoldForm,
    RealEstateForm,
    AssetValuationForm,
    IncomeForm,
)


def _get_or_create_portfolio(user):
    """Helper to ensure the user always has a default portfolio."""
    portfolio = Portfolio.objects.filter(user=user).first()
    if not portfolio:
        portfolio = Portfolio.objects.create(user=user, name="Primary Portfolio", is_default=True)
    return portfolio


@login_required
def dashboard_view(request):
    """Primary Portfolio Dashboard showing Health Score, Asset Allocation, and Alerts."""
    portfolio = _get_or_create_portfolio(request.user)

    analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)
    cat_shares = analytics_p.category_shares()
    chart_labels = [cat.replace("_", " ").title() for cat in cat_shares.keys()]
    chart_data = [float(val * Decimal("100")) for val in cat_shares.values()]

    return render(
        request,
        "portfolio/dashboard.html",
        {
            "portfolio": portfolio,
            "total_value": analytics_p.total_value(),
            "cost_basis": analytics_p.total_cost_basis(),
            "total_gain": analytics_p.total_gain(),
            "score_result": score_result,
            "alerts": alerts,
            "asset_cards": asset_cards,
            "chart_labels": chart_labels,
            "chart_data": chart_data,
            "base_currency": portfolio.base_currency,
        },
    )


@login_required
def asset_list_view(request):
    """Screen: Assets Inventory (Proposal Page 15)."""
    portfolio = _get_or_create_portfolio(request.user)
    assets = portfolio.assets.all()

    analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)

    asset_rows = []
    for a in assets:
        current_val = a.get_current_value()
        gain = current_val - a.cost_basis
        status = "Healthy"
        if a.valuations.exists() and (a.get_latest_valuation().valuation_date):
            from datetime import date
            if (date.today() - a.get_latest_valuation().valuation_date).days > 90:
                status = "Watch"
        asset_rows.append({
            "asset": a,
            "current_val": current_val,
            "gain": gain,
            "status": status,
        })

    return render(request, "portfolio/asset_list.html", {"portfolio": portfolio, "asset_rows": asset_rows})


@login_required
def portfolio_analysis_view(request):
    """Screen: Portfolio Analysis (Proposal Page 16)."""
    portfolio = _get_or_create_portfolio(request.user)
    analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)

    cat_shares = analytics_p.category_shares()
    chart_labels = [cat.replace("_", " ").title() for cat in cat_shares.keys()]
    chart_data = [float(val * Decimal("100")) for val in cat_shares.values()]
    cat_share_items = [(cat.replace("_", " "), float(val * Decimal("100"))) for cat, val in cat_shares.items()]

    return render(
        request,
        "portfolio/portfolio_analysis.html",
        {
            "portfolio": portfolio,
            "total_value": analytics_p.total_value(),
            "score_result": score_result,
            "asset_cards": asset_cards,
            "chart_labels": chart_labels,
            "chart_data": chart_data,
            "cat_share_items": cat_share_items,
        },
    )


@login_required
def health_score_detail_view(request):
    """Screen: Health Score Breakdown (Proposal Page 16)."""
    portfolio = _get_or_create_portfolio(request.user)
    analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)

    return render(
        request,
        "portfolio/health_score_detail.html",
        {
            "portfolio": portfolio,
            "score_result": score_result,
        },
    )


@login_required
def alerts_list_view(request):
    """Screen: Recommendations and Alerts (Proposal Page 16)."""
    portfolio = _get_or_create_portfolio(request.user)
    analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)

    return render(
        request,
        "portfolio/alerts_list.html",
        {
            "portfolio": portfolio,
            "alerts": alerts,
        },
    )


@login_required
def reports_view(request):
    """Screen: Reports Generation, Archive & Download PDF/CSV (Proposal Page 16)."""
    portfolio = _get_or_create_portfolio(request.user)

    if request.method == "POST":
        report_type = request.POST.get("report_type", "pdf").lower()
        period = request.POST.get("period", "all").lower()
        if report_type not in ("pdf", "csv"):
            messages.error(request, "Invalid report format selected.")
            return redirect("reports_view")

        _, payload, content_type, filename = generate_and_archive_report(
            portfolio=portfolio,
            report_type=report_type,
            period=period,
        )
        response = HttpResponse(payload, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    archived_reports = FinancialReport.objects.filter(portfolio=portfolio).order_by("-generated_at", "-id")
    return render(
        request,
        "reports/reports_view.html",
        {
            "portfolio": portfolio,
            "archived_reports": archived_reports,
            "period_choices": PERIOD_CHOICES,
        },
    )


@login_required
def report_download_view(request, report_id):
    """Download an archived PDF or CSV report owned by the authenticated user."""
    report = get_object_or_404(FinancialReport, id=report_id, portfolio__user=request.user)
    payload, content_type, filename = get_report_file_bytes(report)
    response = HttpResponse(payload, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
@require_POST
def report_delete_view(request, report_id):
    """Delete an archived report owned by the authenticated user."""
    report = get_object_or_404(FinancialReport, id=report_id, portfolio__user=request.user)
    delete_archived_report(report)
    messages.success(request, "Archived report deleted.")
    return redirect("reports_view")


WEIGHT_FIELDS = (
    ("weight_profitability", "Profitability"),
    ("weight_diversification", "Diversification"),
    ("weight_liquidity", "Liquidity"),
    ("weight_risk", "Risk Exposure"),
    ("weight_growth", "Growth"),
    ("weight_income", "Income Yield"),
)


def _parse_scoring_weights(post_data):
    """Parse 6 percentage weights into Decimal ratios summing to 1.00."""
    parsed = {}
    total = Decimal("0")
    for field_name, label in WEIGHT_FIELDS:
        raw = str(post_data.get(field_name, "")).strip()
        try:
            pct = Decimal(raw)
        except (InvalidOperation, ValueError):
            return None, f"{label} weight must be a valid number."
        if pct < Decimal("0") or pct > Decimal("100"):
            return None, f"{label} weight must be between 0% and 100%."
        total += pct
        parsed[field_name] = (pct / Decimal("100")).quantize(Decimal("0.01"))

    if total != Decimal("100"):
        return None, f"Scoring weights must sum to exactly 100% (currently {total}%)."
    return parsed, None


def _build_user_json_export(user) -> bytes:
    """Serialize all portfolios, assets, valuations, transactions, and incomes for a user."""
    portfolios_data = []
    for p in Portfolio.objects.filter(user=user).prefetch_related(
        "assets__valuations", "assets__transactions", "assets__incomes", "reports"
    ):
        ss = getattr(p, "score_setting", None)
        assets_data = []
        for a in p.assets.all():
            assets_data.append({
                "id": a.id,
                "name": a.name,
                "category": a.category,
                "is_liquid": a.is_liquid,
                "purchase_price": str(a.purchase_price),
                "purchase_date": a.purchase_date.isoformat(),
                "quantity": str(a.quantity),
                "costs": str(a.costs),
                "valuations": [
                    {
                        "date": v.valuation_date.isoformat(),
                        "value": str(v.value),
                        "source": v.source,
                        "notes": v.notes,
                    }
                    for v in a.valuations.all()
                ],
                "transactions": [
                    {
                        "type": t.transaction_type,
                        "date": t.transaction_date.isoformat(),
                        "quantity": str(t.quantity),
                        "price_per_unit": str(t.price_per_unit),
                        "fees": str(t.fees),
                        "notes": t.notes,
                    }
                    for t in a.transactions.all()
                ],
                "incomes": [
                    {
                        "type": i.income_type,
                        "date": i.received_date.isoformat(),
                        "amount": str(i.amount),
                        "tax_deducted": str(i.tax_deducted),
                        "notes": i.notes,
                    }
                    for i in a.incomes.all()
                ],
            })

        portfolios_data.append({
            "id": p.id,
            "name": p.name,
            "base_currency": p.base_currency,
            "score_setting": {
                field_name: str(getattr(ss, field_name))
                for field_name, _ in WEIGHT_FIELDS
            } if ss else None,
            "assets": assets_data,
            "reports": [
                {
                    "id": r.id,
                    "title": r.title,
                    "report_type": r.report_type,
                    "generated_at": r.generated_at.isoformat(),
                }
                for r in p.reports.all()
            ],
        })

    payload = {
        "exported_at": datetime.now().isoformat(),
        "user": {
            "username": user.username,
            "email": user.email,
            "date_joined": user.date_joined.isoformat(),
        },
        "portfolios": portfolios_data,
    }
    return json.dumps(payload, indent=2).encode("utf-8")


@login_required
def settings_view(request):
    """Screen: Settings and Data Privacy Controls (Proposal Page 16-18)."""
    portfolio = _get_or_create_portfolio(request.user)
    score_setting, _ = ScoreSetting.objects.get_or_create(portfolio=portfolio)
    weight_values = {
        field_name: int((getattr(score_setting, field_name) * Decimal("100")).quantize(Decimal("1")))
        for field_name, _ in WEIGHT_FIELDS
    }

    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "save_weights":
            parsed, err = _parse_scoring_weights(request.POST)
            if err:
                messages.error(request, err)
                weight_values = {
                    field_name: request.POST.get(field_name, weight_values[field_name])
                    for field_name, _ in WEIGHT_FIELDS
                }
            else:
                for field_name, val in parsed.items():
                    setattr(score_setting, field_name, val)
                score_setting.save()
                messages.success(request, "Health score weights saved successfully.")
                return redirect("settings_view")

        elif action == "delete_account":
            if request.POST.get("confirm_delete", "").strip() != "DELETE":
                messages.error(request, "Type DELETE to confirm permanent account deletion.")
                return redirect("settings_view")

            user = request.user
            user_reports_dir = get_reports_root() / str(user.id)
            if user_reports_dir.exists():
                shutil.rmtree(user_reports_dir, ignore_errors=True)
            auth_logout(request)
            user.delete()
            messages.success(request, "Your account and all portfolio data have been permanently deleted.")
            return redirect("root")

    return render(
        request,
        "portfolio/settings_view.html",
        {
            "portfolio": portfolio,
            "weights": weight_values,
        },
    )


@login_required
def settings_export_view(request):
    """Export all user portfolio data as JSON or CSV."""
    portfolio = _get_or_create_portfolio(request.user)
    fmt = request.GET.get("format", "json").lower()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if fmt == "csv":
        payload = build_csv_report(portfolio, period="all")
        response = HttpResponse(payload, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="wealthwatch_export_{stamp}.csv"'
        return response

    payload = _build_user_json_export(request.user)
    response = HttpResponse(payload, content_type="application/json; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="wealthwatch_export_{stamp}.json"'
    return response


@login_required
def asset_create_view(request, asset_type):
    """Screen: Add or Edit Asset (Proposal Page 16)."""
    portfolio = _get_or_create_portfolio(request.user)

    form_mapping = {
        "stock": (StockForm, "Stock"),
        "bond": (BondForm, "Bond"),
        "fund": (FundForm, "Mutual Fund / ETF"),
        "cash": (CashAccountForm, "Cash / Bank Deposit"),
        "gold": (GoldForm, "Gold"),
        "realestate": (RealEstateForm, "Real Estate / Land"),
    }

    if asset_type not in form_mapping:
        messages.error(request, "Invalid asset type selected.")
        return redirect("dashboard")

    form_class, display_name = form_mapping[asset_type]

    if request.method == "POST":
        form = form_class(request.POST)
        if form.is_valid():
            asset = form.save(commit=False)
            asset.portfolio = portfolio
            asset.save()
            AssetValuation.objects.create(
                asset=asset,
                valuation_date=asset.purchase_date,
                value=asset.cost_basis,
                source=AssetValuation.Source.MANUAL,
                notes="Initial acquisition valuation",
            )
            messages.success(request, f"{display_name} '{asset.name}' recorded successfully.")
            return redirect("dashboard")
    else:
        form = form_class()

    return render(
        request,
        "portfolio/asset_form.html",
        {
            "form": form,
            "display_name": display_name,
            "asset_type": asset_type,
            "portfolio": portfolio,
        },
    )


@login_required
def asset_detail_view(request, asset_id):
    """Screen: Asset Detail & Update Valuation (Proposal Page 16)."""
    asset = get_object_or_404(Asset, id=asset_id, portfolio__user=request.user)
    valuations = asset.valuations.all()
    incomes = asset.incomes.all()

    if request.method == "POST":
        if "submit_valuation" in request.POST:
            v_form = AssetValuationForm(request.POST)
            if v_form.is_valid():
                val = v_form.save(commit=False)
                val.asset = asset
                val.save()
                messages.success(request, f"New valuation of PKR {val.value} added to history.")
                return redirect("asset_detail", asset_id=asset.id)
        elif "submit_income" in request.POST:
            i_form = IncomeForm(request.POST)
            if i_form.is_valid():
                inc = i_form.save(commit=False)
                inc.asset = asset
                inc.save()
                messages.success(request, f"Income of PKR {inc.amount} recorded.")
                return redirect("asset_detail", asset_id=asset.id)

    return render(
        request,
        "portfolio/asset_detail.html",
        {
            "asset": asset,
            "valuations": valuations,
            "incomes": incomes,
            "valuation_form": AssetValuationForm(),
            "income_form": IncomeForm(),
        },
    )
