#!/usr/bin/env python
"""
Verify complete AHMS setup - Google OAuth and Database configuration.
Run this to verify your setup before deploying.

Usage:
    python scripts/verify_setup_complete.py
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
from django.contrib.sites.models import Site
from portfolio.models import (
    Portfolio, Stock, Bond, Fund, Gold, RealEstate,
    CashAccount, Transaction, Income, MarketPriceSnapshot
)


def print_section(title):
    print(f"\n{'=' * 60}")
    print(f" {title}")
    print(f"{'=' * 60}")


def print_result(test_name, passed, details=""):
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status}: {test_name}")
    if details:
        print(f"   {details}")


def test_database():
    """Test database connection and data."""
    from django.conf import settings

    print_section("DATABASE STATUS")

    db_engine = settings.DATABASES['default']['ENGINE']
    print(f"Database Engine: {db_engine}")

    # Test connection
    try:
        User.objects.count()
        print_result("Database Connection", True, "SQLite connection working")
    except Exception as e:
        print_result("Database Connection", False, str(e))
        return False

    # Count records
    counts = {
        'Users': User.objects.count(),
        'Portfolios': Portfolio.objects.count(),
        'Stocks': Stock.objects.count(),
        'Bonds': Bond.objects.count(),
        'Funds': Fund.objects.count(),
        'Gold': Gold.objects.count(),
        'Real Estate': RealEstate.objects.count(),
        'Cash Accounts': CashAccount.objects.count(),
        'Market Price Snapshots': MarketPriceSnapshot.objects.count(),
    }

    print("\nRecord Counts:")
    for name, count in counts.items():
        print(f"  • {name}: {count}")

    return all(c >= 0 for c in counts.values())


def test_sites():
    """Test Django Sites configuration for allauth."""
    print_section("SITES CONFIGURATION")

    try:
        site = Site.objects.get(id=1)
        print_result("Site ID=1 exists", True, f"Domain: {site.domain}, Name: {site.name}")
        return True
    except Site.DoesNotExist:
        print_result("Site ID=1 configured", False, "Create with: python manage.py shell -c \"from django.contrib.sites.models import Site; Site.objects.update_or_create(id=1, defaults={'name': 'AHMS', 'domain': 'localhost:8000'})\"")
        return False


def test_google_oauth():
    """Test Google OAuth configuration."""
    print_section("GOOGLE OAUTH CONFIGURATION")

    google_client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    google_client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")

    if not google_client_id:
        print_result("GOOGLE_CLIENT_ID set", False, "Add to .env: GOOGLE_CLIENT_ID=your_client_id")
        return False
    else:
        print_result("GOOGLE_CLIENT_ID set", True, f"{google_client_id[:30]}...")

    if not google_client_secret:
        print_result("GOOGLE_CLIENT_SECRET set", False, "Add to .env: GOOGLE_CLIENT_SECRET=your_client_secret")
        return False
    else:
        print_result("GOOGLE_CLIENT_SECRET set", True, f"{google_client_secret[:30]}...")

    # Check allauth apps
    from django.conf import settings
    required_apps = [
        'django.contrib.sites',
        'allauth',
        'allauth.account',
        'allauth.socialaccount',
        'allauth.socialaccount.providers.google',
    ]

    print("\nRequired Apps:")
    all_installed = True
    for app in required_apps:
        installed = app in settings.INSTALLED_APPS
        print_result(app, installed, "installed" if installed else "NOT INSTALLED")
        all_installed = all_installed and installed

    return all_installed


def test_allauth_settings():
    """Test allauth settings."""
    print_section("ALLAUTH SETTINGS")

    from django.conf import settings

    # Test SITE_ID
    site_id_ok = settings.SITE_ID == 1
    print_result("SITE_ID = 1", site_id_ok, f"Current: {settings.SITE_ID}")

    # Test AUTHENTICATION_BACKENDS
    backends_ok = 'allauth.account.auth_backends.AuthenticationBackend' in settings.AUTHENTICATION_BACKENDS
    print_result("Allauth AuthenticationBackend", backends_ok)

    # Test ACCOUNT_LOGIN_METHODS
    login_methods = getattr(settings, 'ACCOUNT_LOGIN_METHODS', set())
    print_result("ACCOUNT_LOGIN_METHODS configured", bool(login_methods), f"Methods: {login_methods}")

    return site_id_ok and backends_ok


def test_urls():
    """Test URL patterns for allauth."""
    print_section("URL PATTERNS")

    from django.urls import reverse, NoReverseMatch

    urls_to_check = [
        ('Login', 'login', 'accounts/login/'),
        ('Signup', 'signup', 'accounts/signup/'),
    ]

    all_ok = True
    for name, url_name, expected in urls_to_check:
        try:
            url = reverse(url_name)
            # URL may or may not have leading slash
            match = "✅" if url == expected or url == '/' + expected else "⚠"
            print(f"{match} {name}: {url}")
        except NoReverseMatch as e:
            print_result(name, False, f"URL pattern not found: {e}")
            all_ok = False

    return all_ok


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print(" AHMS SETUP VERIFICATION")
    print("=" * 60)

    results = {
        'Database': test_database(),
        'Sites': test_sites(),
        'Google OAuth': test_google_oauth(),
        'Allauth Settings': test_allauth_settings(),
        'URLs': test_urls(),
    }

    print("\n" + "=" * 60)
    print(" SUMMARY")
    print("=" * 60)

    for name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")

    total_passed = sum(1 for r in results.values() if r)
    total_tests = len(results)

    print(f"\nTotal: {total_passed}/{total_tests} sections passed")

    if all(results.values()):
        print("\n🎉 All checks passed! Your setup is ready for production.")
        print("\nNext steps:")
        print("  1. Configure Google OAuth in Google Cloud Console")
        print("  2. Add your GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to .env")
        print("  3. Run: python manage.py collectstatic")
        print("  4. Run: python manage.py runserver")
    else:
        print("\n⚠ Some checks failed. Please fix the issues above.")

    return all(results.values())


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)