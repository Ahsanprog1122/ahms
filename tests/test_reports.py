"""Tests for portfolio PDF/CSV report generation, archival, and download."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from portfolio.models import FinancialReport, Portfolio, Stock


@pytest.fixture
def user_with_portfolio(db, settings, tmp_path):
    settings.REPORTS_EXPORT_DIR = str(tmp_path)
    user = User.objects.create_user(
        username="report_user",
        email="report@ahms.internal",
        password="TestPassword123!",
    )
    portfolio = Portfolio.objects.create(
        user=user,
        name="Alpha PKR Portfolio",
        base_currency="PKR",
    )
    Stock.objects.create(
        portfolio=portfolio,
        name="Systems Limited",
        ticker="SYS",
        quantity=Decimal("100.0000"),
        purchase_price=Decimal("400.00"),
        latest_price=Decimal("450.00"),
        purchase_date=date(2026, 1, 15),
    )
    return user, portfolio


@pytest.mark.django_db
def test_generate_and_download_pdf_api(client, user_with_portfolio):
    user, portfolio = user_with_portfolio
    client.force_login(user)

    resp = client.post(
        reverse("api_report_generate"),
        data={"report_type": "pdf", "period": "ytd"},
        content_type="application/json",
    )
    assert resp.status_code == 200
    assert resp["Content-Type"] == "application/pdf"
    assert "attachment;" in resp["Content-Disposition"]
    assert ".pdf" in resp["Content-Disposition"]
    assert resp.content.startswith(b"%PDF-")

    report = FinancialReport.objects.get(portfolio=portfolio, report_type="pdf")
    assert "YTD" in report.title

    # Re-download archived report
    dl = client.get(reverse("report_download", args=[report.id]))
    assert dl.status_code == 200
    assert dl["Content-Type"] == "application/pdf"
    assert dl.content.startswith(b"%PDF-")


@pytest.mark.django_db
def test_generate_and_download_csv_api_and_view(client, user_with_portfolio):
    user, portfolio = user_with_portfolio
    client.force_login(user)

    # API CSV generation
    resp = client.post(
        reverse("api_report_generate"),
        data={"report_type": "csv", "period": "12m"},
        content_type="application/json",
    )
    assert resp.status_code == 200
    assert resp["Content-Type"].startswith("text/csv")
    body = resp.content.decode("utf-8-sig")
    assert "Alpha PKR Portfolio" in body
    assert "Systems Limited" in body

    # Direct form POST to reports_view
    form_resp = client.post(
        reverse("reports_view"),
        data={"report_type": "pdf", "period": "all"},
    )
    assert form_resp.status_code == 200
    assert form_resp["Content-Type"] == "application/pdf"
    assert form_resp.content.startswith(b"%PDF-")

    # Archived list shows both reports
    page = client.get(reverse("reports_view"))
    assert page.status_code == 200
    assert "2 archived" in page.content.decode("utf-8")


@pytest.mark.django_db
def test_report_tenant_isolation_and_delete(client, user_with_portfolio):
    user, portfolio = user_with_portfolio
    other_user = User.objects.create_user(
        username="other_user",
        email="other@ahms.internal",
        password="TestPassword123!",
    )

    client.force_login(user)
    client.post(
        reverse("api_report_generate"),
        data={"report_type": "csv", "period": "all"},
        content_type="application/json",
    )
    report = FinancialReport.objects.get(portfolio=portfolio)

    # Other user cannot download or delete
    client.force_login(other_user)
    assert client.get(reverse("report_download", args=[report.id])).status_code == 404
    assert client.post(reverse("report_delete", args=[report.id])).status_code == 404
    assert FinancialReport.objects.filter(id=report.id).exists()

    # Owner can delete
    client.force_login(user)
    del_resp = client.post(reverse("report_delete", args=[report.id]))
    assert del_resp.status_code == 302
    assert not FinancialReport.objects.filter(id=report.id).exists()
