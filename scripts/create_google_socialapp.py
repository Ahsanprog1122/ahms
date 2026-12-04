#!/usr/bin/env python
"""
Create Google SocialApp for django-allauth.

Run this after setting your actual Google OAuth credentials in .env:
    python scripts/create_google_socialapp.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, os.getcwd())
django.setup()

from allauth.socialaccount.models import SocialApp

def create_google_socialapp():
    """Create Google SocialApp for allauth."""

    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")

    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        print("❌ Error: GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set in .env")
        print("\nPlease:")
        print("  1. Get your credentials from Google Cloud Console:")
        print("     https://console.cloud.google.com/apis/credentials")
        print("  2. Add to your .env file:")
        print("     GOOGLE_CLIENT_ID=your_actual_client_id")
        print("     GOOGLE_CLIENT_SECRET=your_actual_client_secret")
        return False

    if GOOGLE_CLIENT_ID == "YOUR_GOOGLE_CLIENT_ID_HERE" or GOOGLE_CLIENT_SECRET == "YOUR_GOOGLE_CLIENT_SECRET_HERE":
        print("❌ Error: Placeholder values detected in .env")
        print("\nPlease replace placeholder values with your actual Google OAuth credentials.")
        return False

    # Create or update the Google SocialApp
    app, created = SocialApp.objects.update_or_create(
        provider='google',
        defaults={
            'name': 'Google',
            'client_id': GOOGLE_CLIENT_ID,
            'secret': GOOGLE_CLIENT_SECRET,
        }
    )

    if created:
        print(f"✅ Google SocialApp created successfully!")
    else:
        print(f"✅ Google SocialApp updated successfully!")

    print(f"   Provider: {app.provider}")
    print(f"   Name: {app.name}")
    print(f"   Client ID: {app.client_id[:40]}{'...' if len(app.client_id) > 40 else ''}")
    print(f"   Secret: {'*' * 20}")

    # Associate with Site ID 1
    app.sites.set([1])
    print(f"   Associated with Site ID: 1")

    return True


if __name__ == "__main__":
    success = create_google_socialapp()
    sys.exit(0 if success else 1)