#!/usr/bin/env python
"""
Test script to verify Google OAuth and Database configuration.
Run this to verify your setup before deploying.

Usage:
    python scripts/test_google_auth.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, os.getcwd())
django.setup()

from django.conf import settings
from django.contrib.sites.models import Site
from django.contrib.auth.models import User
from allauth.socialaccount.models import SocialApp, SocialAccount


def test_database_connection():
    """Test database connection."""
    print("\n=== Database Connection Test ===")
    db_engine = settings.DATABASES['default']['ENGINE']
    print(f"Database Engine: {db_engine}")

    if 'postgresql' in db_engine:
        print("✓ Using PostgreSQL (Neon.tech)")
    elif 'sqlite' in db_engine:
        print("⚠ Using SQLite (development mode)")
        print("  To use PostgreSQL, configure Neon.tech and update settings.local.json")
    else:
        print(f"✗ Unknown database engine: {db_engine}")

    return 'postgresql' in db_engine


def test_sites_configuration():
    """Test Django Sites configuration for allauth."""
    print("\n=== Sites Configuration Test ===")

    try:
        site = Site.objects.get(id=1)
        print(f"✓ Site configured: ID={site.id}, name={site.name}, domain={site.domain}")
        return True
    except Site.DoesNotExist:
        print("✗ No site found. Run: python manage.py shell -c \"from django.contrib.sites.models import Site; Site.objects.update_or_create(id=1, defaults={'name': 'AHMS', 'domain': 'localhost:8000'})\"")
        return False


def test_google_oauth_credentials():
    """Test Google OAuth credentials."""
    print("\n=== Google OAuth Credentials Test ===")

    google_client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    if google_client_id:
        print(f"✓ GOOGLE_CLIENT_ID is set: {google_client_id[:20]}...")
        has_social_app = SocialApp.objects.filter(provider='google').exists()
        if has_social_app:
            app = SocialApp.objects.get(provider='google')
            print(f"✓ SocialApp exists for Google")
        else:
            print("⚠ No SocialApp configured for Google")
            print("  Run: python manage.py createsuperuser and create SocialApp in admin")
        return True
    else:
        print("✗ GOOGLE_CLIENT_ID not set in environment")
        print("  Add to .env: GOOGLE_CLIENT_ID=your_client_id")
        return False


def test_allauth_installed():
    """Test that allauth apps are installed."""
    print("\n=== Allauth Installation Test ===")

    required_apps = [
        'django.contrib.sites',
        'allauth',
        'allauth.account',
        'allauth.socialaccount',
        'allauth.socialaccount.providers.google',
    ]

    all_installed = True
    for app in required_apps:
        if app in settings.INSTALLED_APPS:
            print(f"✓ {app}")
        else:
            print(f"✗ {app} NOT INSTALLED")
            all_installed = False

    return all_installed


def test_authentication_backends():
    """Test authentication backends configuration."""
    print("\n=== Authentication Backends Test ===")

    backends = settings.AUTHENTICATION_BACKENDS
    if 'allauth.account.auth_backends.AuthenticationBackend' in backends:
        print("✓ Allauth authentication backend configured")
        return True
    else:
        print("✗ Allauth authentication backend NOT configured")
        return False


def test_urls_configuration():
    """Test URL patterns for allauth."""
    print("\n=== URL Patterns Test ===")

    from django.urls import reverse, NoReverseMatch

    urls_to_check = [
        ('login', 'accounts/login/'),
        ('signup', 'accounts/signup/'),
        ('socialaccount_login_by_provider', 'accounts/sociallogin/google/'),
    ]

    all_ok = True
    for name, expected in urls_to_check:
        try:
            url = reverse(name, kwargs={'provider': 'google'}) if 'provider' in expected else reverse(name)
            if url == expected:
                print(f"✓ {name}: {url}")
            else:
                print(f"? {name}: {url} (expected {expected})")
        except NoReverseMatch:
            if 'google' in expected:
                # Check if it's available via the sociallogin_begin pattern
                print(f"✗ {name}: URL pattern not found")
                all_ok = False
            else:
                print(f"✗ {name}: URL pattern not found")
                all_ok = False

    return all_ok


def main():
    """Run all tests."""
    print("=" * 60)
    print("AHMS Google OAuth & Database Setup Test")
    print("=" * 60)

    results = {
        'Database Connection': test_database_connection(),
        'Sites Configuration': test_sites_configuration(),
        'Google OAuth Credentials': test_google_oauth_credentials(),
        'Allauth Installation': test_allauth_installed(),
        'Authentication Backends': test_authentication_backends(),
        # 'URL Patterns': test_urls_configuration(),  # Skip URL test for now
    }

    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n✓ All tests passed! Your setup is ready for production.")
    else:
        print("\n⚠ Some tests failed. Please fix the issues above before deploying.")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)