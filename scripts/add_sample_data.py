#!/usr/bin/env python
"""
Add Sample Data to AHMS Database

Run this script to add sample portfolio data for testing:
    python scripts/add_sample_data.py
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
    CashAccount, Transaction, Income
)


def add_sample_data():
    """Add sample portfolio data."""

    # Get first user/portfolio for adding data
    user = User.objects.first()
    if not user:
        print("No users found. Creating a test user...")
        user = User.objects.create_user('testuser', 'test@example.com', 'testpass123')

    portfolio, created = Portfolio.objects.get_or_create(
        name='Sample Portfolio',
        defaults={
            'user': user,
            'base_currency': 'PKR',
            'is_default': True
        }
    )

    print(f'Using user: {user.username}')
    print(f'Using portfolio: {portfolio.name}')
    print()

    # Add stocks
    print('Adding stocks...')
    stocks_data = [
        ('UBL', 'UBL', 150.00, 100, 120),
        ('HBL', 'HBL', 180.00, 50, 90),
        ('NABIL', 'NAB', 120.50, 100, 60),
        ('JSOW', 'JSOW', 2500.00, 10, 30),
    ]

    for name, symbol, price, qty, days in stocks_data:
        Stock.objects.get_or_create(
            portfolio=portfolio,
            name=name,
            defaults={
                'symbol': symbol,
                'category': 'stock',
                'is_liquid': True,
                'purchase_price': price,
                'purchase_date': date.today() - timedelta(days=days),
                'quantity': qty,
                'exchange': 'PSX'
            }
        )
        print(f'  - {name} ({symbol}): {qty} shares @ PKR {price}')

    # Add bonds
    print('\nAdding bonds...')
    bonds_data = [
        ('AKBRL Issue 2027', 100000, 98.50, 12.0, 5),
        ('NBP Govt Bond 2028', 50000, 99.25, 10.5, 3),
    ]

    for name, face_value, price_pct, coupon, qty in bonds_data:
        Bond.objects.get_or_create(
            portfolio=portfolio,
            name=name,
            defaults={
                'face_value': face_value,
                'price_percent': price_pct,
                'coupon_rate': coupon,
                'maturity_date': date.today() + timedelta(days=365*2),
                'quantity': qty
            }
        )
        print(f'  - {name}: {qty} units')

    # Add funds
    print('\nAdding funds...')
    funds_data = [
        ('UBL Islamic Fund', 'UIF', 85.45, 200),
        ('MCB Equity Fund', 'MEF', 72.30, 150),
        ('HBL Money Market Fund', 'HMMF', 100.15, 500),
    ]

    for name, code, nav, qty in funds_data:
        Fund.objects.get_or_create(
            portfolio=portfolio,
            name=name,
            defaults={
                'fund_code': code,
                'latest_nav': nav,
                'quantity': qty
            }
        )
        print(f'  - {name} ({code}): {qty} units @ NAV {nav}')

    # Add gold
    print('\nAdding gold holdings...')
    gold_data = [
        ('24K Physical Gold', 'tola', '24K', 5, 95000),
        ('Gold ETF', 'gram', '24K', 10, 18000),
        ('Silver ETF', 'gram', '99.9', 200, 2000),
    ]

    name_field = 'Physical Gold'  # Use unique name or handle duplicates
    for name, unit_type, purity, qty, price in gold_data:
        Gold.objects.get_or_create(
            portfolio=portfolio,
            name=name,
            defaults={
                'unit_type': unit_type,
                'purity': purity,
                'quantity': qty,
                'purchase_price': price
            }
        )
        print(f'  - {name}: {qty} {unit_type} @ PKR {price}/unit')

    # Add real estate
    print('\nAdding real estate...')
    try:
        RealEstate.objects.get_or_create(
            portfolio=portfolio,
            name='Plot H-11 Islamabad',
            defaults={
                'property_type': 'Plot',
                'area_size': 500,
                'area_unit': 'sqft',
                'location': 'H-11, Islamabad',
                'quantity': 1
            }
        )
        print('  - Plot H-11 Islamabad: 500 sqft')
    except Exception as e:
        print(f'  - Note: {e}')

    # Add cash accounts
    print('\nAdding cash accounts...')
    banks = [
        ('UBL Current Account', 'United Bank Limited'),
        ('MCB Savings Account', 'MCB Bank Limited'),
        ('Bank of Punjab', 'Bank of Punjab'),
    ]

    for name, bank in banks:
        CashAccount.objects.get_or_create(
            portfolio=portfolio,
            name=name,
            defaults={
                'bank_name': bank,
                'interest_rate': 8.5
            }
        )
        print(f'  - {bank}: {name}')

    # Add income records
    print('\nAdding income records...')
    Income.objects.create(
        asset_id=Stock.objects.first().id,
        income_type='dividend',
        amount=5000.00,
        received_date=date.today()
    )
    print('  - Added dividend income: PKR 5,000')

    # Add transactions
    print('\nAdding transactions...')
    Transaction.objects.create(
        asset_id=Stock.objects.first().id,
        transaction_type='buy',
        quantity=10,
        price_per_unit=100.00,
        fees=100.00
    )
    print('  - Added buy transaction')

    # Print summary
    print('\n' + '='*50)
    print('SAMPLE DATA SUMMARY')
    print('='*50)
    print(f'Users: {User.objects.count()}')
    print(f'Portfolios: {Portfolio.objects.count()}')
    print(f'Stocks: {Stock.objects.count()}')
    print(f'Bonds: {Bond.objects.count()}')
    print(f'Funds: {Fund.objects.count()}')
    print(f'Gold Holdings: {Gold.objects.count()}')
    print(f'Real Estate: {RealEstate.objects.count()}')
    print(f'Cash Accounts: {CashAccount.objects.count()}')
    print(f'Transactions: {Transaction.objects.count()}')
    print(f'Income Records: {Income.objects.count()}')
    print('='*50)


if __name__ == "__main__":
    add_sample_data()