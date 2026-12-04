#!/usr/bin/env python
"""
Show Current Data in AHMS Database

Run this script to see what data exists:
    python scripts/show_current_data.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, os.getcwd())
django.setup()

from datetime import date, timedelta
from django.contrib.auth.models import User
from portfolio.models import (
    Portfolio, Stock, Bond, Fund, Gold, RealEstate,
    CashAccount, Transaction, Income, MarketPriceSnapshot
)


def show_current_data():
    """Display current data in the database."""

    print("=" * 60)
    print("AHMS DATABASE CONTENTS")
    print("=" * 60)

    # Users
    print("\n📋 USERS (auth_user)")
    print("-" * 40)
    users = User.objects.all()
    for user in users:
        print(f"  • {user.username} ({user.email})")
    print(f"  Total: {User.objects.count()} users")

    # Portfolios
    print("\n📊 PORTFOLIOS")
    print("-" * 40)
    for p in Portfolio.objects.all():
        assets = p.assets.count()
        print(f"  • {p.name} ({p.base_currency}) - {assets} assets")
    print(f"  Total: {Portfolio.objects.count()} portfolios")

    # Assets by type
    print("\n📦 ASSETS BY TYPE")
    print("-" * 40)
    print(f"  • Stocks: {Stock.objects.count()}")
    print(f"  • Bonds: {Bond.objects.count()}")
    print(f"  • Funds: {Fund.objects.count()}")
    print(f"  • Gold: {Gold.objects.count()}")
    print(f"  • Real Estate: {RealEstate.objects.count()}")
    print(f"  • Cash Accounts: {CashAccount.objects.count()}")

    # Detailed assets
    print("\n💎 DETAILED ASSETS")
    print("-" * 40)

    print("\n  📈 STOCKS:")
    for s in Stock.objects.all()[:5]:
        print(f"    - {s.name} ({s.ticker}): {s.quantity} shares @ PKR {s.purchase_price}")

    print("\n  📜 BONDS:")
    for b in Bond.objects.all()[:5]:
        print(f"    - {b.name}: {b.face_value} face value @ {b.coupon_rate}% coupon")

    # Market data
    print("\n📈 MARKET DATA")
    print("-" * 40)
    print(f"  Market Price Snapshots: {MarketPriceSnapshot.objects.count()}")
    print(f"  Transactions: {Transaction.objects.count()}")
    print(f"  Income Records: {Income.objects.count()}")

    # Portfolio value
    print("\n💰 PORTFOLIO VALUES")
    print("-" * 40)
    for p in Portfolio.objects.all():
        total_value = 0
        for asset in p.assets.all():
            if hasattr(asset, 'latest_price') and asset.latest_price:
                total_value += asset.latest_price * getattr(asset, 'quantity', 0)
        print(f"  {p.name}: PKR {total_value:,.2f}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    show_current_data()