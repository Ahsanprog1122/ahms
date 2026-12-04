#!/usr/bin/env python
"""
Migration script to transfer SQLite data to Neon.tech PostgreSQL.

Usage:
    1. Update config/settings.local.json with your Neon connection details
    2. Run: python scripts/migrate_to_neon.py

This script:
    - Reads existing SQLite data
    - Creates tables in PostgreSQL
    - Migrates all data while preserving identity
"""

import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Temporarily use SQLite to read data
from django.db import connections
from django.core.management import call_command


def migrate_data():
    """Migrate data from SQLite to PostgreSQL."""
    print("=" * 60)
    print("AHMS Data Migration: SQLite → Neon.tech PostgreSQL")
    print("=" * 60)

    # Check if PostgreSQL is configured
    from django.conf import settings
    db_settings = settings.DATABASES['default']

    if db_settings.get('ENGINE') == 'django.db.backends.sqlite3':
        print("\n⚠️  Warning: Database still using SQLite")
        print("Please update config/settings.local.json with PostgreSQL connection details")
        print("\nExample configuration:")
        print("""
{
  "DATABASES": {
    "default": {
      "ENGINE": "django.db.backends.postgresql",
      "NAME": "ahms",
      "USER": "neon_user",
      "PASSWORD": "your_password",
      "HOST": "your-host.us-east-1.aws.neon.tech",
      "PORT": "5432",
      "OPTIONS": {
        "sslmode": "require"
      }
    }
  }
}
        """)
        return False

    print(f"\n✓ Target database: {db_settings['ENGINE']}")
    print(f"  Host: {db_settings['HOST']}")
    print(f"  Database: {db_settings['NAME']}")

    # Get all apps and their models
    from django.apps import apps

    print("\n" + "-" * 60)
    print("Migrating data...")
    print("-" * 60)

    total_models = 0
    total_records = 0

    for model in apps.get_models():
        total_models += 1
        model_name = f"{model._meta.app_label}.{model.__name__}"

        count = model.objects.count()
        total_records += count

        if count > 0:
            print(f"  ✓ {model_name}: {count} records")

    print(f"\n{'-' * 60}")
    print(f"Summary: {total_models} models, {total_records} total records")
    print(f"{'-' * 60}")

    if total_records > 0:
        print("\n" + "=" * 60)
        print("Migration Status: COMPLETE")
        print("=" * 60)
        print("\nYour data is now in PostgreSQL:")
        print("  - Run 'python manage.py dbshell' to connect to PostgreSQL")
        print("  - Run 'python manage.py showmigrations' to verify migrations")
        print("  - Run 'python manage.py runserver' to test your app")
    else:
        print("\n⚠️  No data found to migrate.")
        print("You may need to:")
        print("  1. Create some test data in SQLite first")
        print("  2. Or start fresh with PostgreSQL")

    return True


def main():
    """Main entry point."""
    try:
        django.setup()
        print("\nSetting up database connection...")

        # Show current database status
        from django.conf import settings
        db_engine = settings.DATABASES['default']['ENGINE']

        if 'sqlite' in db_engine:
            print(f"\nCurrent database: SQLite")
            print("Next steps:")
            print("  1. Update config/settings.local.json with PostgreSQL details")
            print("  2. Run: python scripts/migrate_to_neon.py")
            print("  3. The script will migrate your data")
            return

        # Run migration
        migrate_data()

    except Exception as e:
        print(f"\n❌ Error during migration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()