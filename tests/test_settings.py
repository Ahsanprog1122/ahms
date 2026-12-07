"""Tests for portfolio settings: scoring weights, full data export, and account deletion."""

import json
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from portfolio.models import Portfolio, ScoreSetting, Stock


@pytest.fixture
def settings_user(db):
    user = User.objects.create_user(
        username="settings_user",
        email="settings@ahms.internal",
        password="TestPassword123!",
    )
    portfolio = Portfolio.objects.create(
        user=user,
        name="Settings PKR Portfolio",
        base_currency="PKR",
    )
    Stock.objects.create(
        portfolio=portfolio,
        name="Lucky Cement",
        ticker="LUCK",
        quantity=Decimal("50.0000"),
        purchase_price=Decimal("800.00"),
        latest_price=Decimal("850.00"),
        purchase_date=date(2026, 2, 1),
    )
    return user, portfolio


@pytest.mark.django_db
def test_save_scoring_weights_validation_and_persistence(client, settings_user):
    user, portfolio = settings_user
    client.force_login(user)

    # Invalid sum (!= 100) must not overwrite ScoreSetting
    bad_resp = client.post(
        reverse("settings_view"),
        data={
            "action": "save_weights",
            "weight_profitability": "50",
            "weight_diversification": "20",
            "weight_liquidity": "15",
            "weight_risk": "15",
            "weight_growth": "15",
            "weight_income": "10",
        },
    )
    assert bad_resp.status_code == 200
    ss = ScoreSetting.objects.get(portfolio=portfolio)
    assert ss.weight_profitability == Decimal("0.25")

    # Valid sum == 100 persists cleanly
    good_resp = client.post(
        reverse("settings_view"),
        data={
            "action": "save_weights",
            "weight_profitability": "30",
            "weight_diversification": "20",
            "weight_liquidity": "15",
            "weight_risk": "15",
            "weight_growth": "10",
            "weight_income": "10",
        },
    )
    assert good_resp.status_code == 302
    ss.refresh_from_db()
    assert ss.weight_profitability == Decimal("0.30")
    assert ss.weight_growth == Decimal("0.10")


@pytest.mark.django_db
def test_settings_data_export_json_and_csv(client, settings_user):
    user, portfolio = settings_user
    client.force_login(user)

    json_resp = client.get(reverse("settings_export") + "?format=json")
    assert json_resp.status_code == 200
    assert json_resp["Content-Type"].startswith("application/json")
    data = json.loads(json_resp.content.decode("utf-8"))
    assert data["user"]["username"] == "settings_user"
    assert data["portfolios"][0]["name"] == "Settings PKR Portfolio"
    assert data["portfolios"][0]["assets"][0]["name"] == "Lucky Cement"

    csv_resp = client.get(reverse("settings_export") + "?format=csv")
    assert csv_resp.status_code == 200
    assert csv_resp["Content-Type"].startswith("text/csv")
    assert "Lucky Cement" in csv_resp.content.decode("utf-8-sig")


@pytest.mark.django_db
def test_settings_delete_account_requires_confirmation(client, settings_user):
    user, portfolio = settings_user
    client.force_login(user)

    # Wrong confirmation string keeps account intact
    bad_del = client.post(
        reverse("settings_view"),
        data={"action": "delete_account", "confirm_delete": "NO"},
    )
    assert bad_del.status_code == 302
    assert User.objects.filter(id=user.id).exists()

    # Exact "DELETE" deletes user & cascades portfolio
    good_del = client.post(
        reverse("settings_view"),
        data={"action": "delete_account", "confirm_delete": "DELETE"},
    )
    assert good_del.status_code == 302
    assert good_del.url == reverse("root")
    assert not User.objects.filter(id=user.id).exists()
    assert not Portfolio.objects.filter(id=portfolio.id).exists()
