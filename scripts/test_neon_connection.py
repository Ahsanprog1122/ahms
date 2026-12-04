#!/usr/bin/env python
"""
Test Neon.tech PostgreSQL connection.

Usage:
    1. Update config/settings.local.json with your Neon credentials
    2. Run: python scripts/test_neon_connection.py
"""

import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Temporarily modify settings to use PostgreSQL for test
from django.conf import settings

def test_neon_connection():
    """Test connection to Neon.tech database."""
    from django.db import connection
    from django.core.management import call_command

    print("=" * 60)
    print("Testing Neon.tech PostgreSQL Connection")
    print("=" * 60)

    db_settings = settings.DATABASES['default']
    print(f"\nDatabase Engine: {db_settings['ENGINE']}")

    if 'sqlite' in db_settings.get('ENGINE', ''):
        print("\n⚠️  Current database is still SQLite")
        print("Please update config/settings.local.json with PostgreSQL details")
        return False

    print(f"Host: {db_settings.get('HOST', 'N/A')}")
    print(f"Port: {db_settings.get('PORT', 'N/A')}")
    print(f"Database: {db_settings.get('NAME', 'N/A')}")

    try:
        # Test connection
        cursor = connection.cursor()
        cursor.execute("SELECT 1;")
        result = cursor.fetchone()

        if result[0] == 1:
            print("\n✓ Connection successful!")

            # Check current tables
            cursor.execute("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public'
                ORDER BY tablename;
            """)
            tables = [row[0] for row in cursor.fetchall()]

            if tables:
                print(f"\nTables in database ({len(tables)} found):")
                for table in tables:
                    print(f"  - {table}")
            else:
                print("\nNo tables found. Run 'python manage.py migrate' first.")

            return True
        else:
            print("\n✗ Unexpected query result")
            return False

    except Exception as e:
        print(f"\n✗ Connection failed: {e}")
        return False


def test_migrations():
    """Check if migrations are applied."""
    from django.core.management import call_command
    from io import StringIO

    print("\n" + "-" * 60)
    print("Checking Migration Status")
    print("-" * 60)

    # Capture migration output
    output = StringIO()
    call_command('showmigrations', stdout=output)
    migration_status = output.getvalue()

    # Count applied vs unapplied
    applied = migration_status.count('[')
    lines = migration_status.strip().split('\n')

    # Find unapplied migrations
    unapplied = [line for line in lines if '[ ]' in line and not '[X]' in line]

    if unapplied:
        print(f"\n⚠️  {len(unapplied)} unapplied migration(s) found")
        print("Run 'python manage.py migrate' to apply them")
        return False
    else:
        print(f"\n✓ All {applied} migrations applied")
        return True


def main():
    """Main entry point."""
    try:
        django.setup()

        print("\nConfiguration loaded from:")
        print(f"  - config/settings.py (base)")
        print(f"  - config/settings.local.json (local overrides)")

        # Test connection
        conn_success = test_neon_connection()

        # Test migrations if connection succeeded
        if not isinstance(settings.DATABASES['default'].get('ENGINE', ''), str) or \
           'sqlite' in settings.DATABASES['default'].get('ENGINE', ''):
            pass
        elif conn_success:
            test_migrations()

        print("\n" + "=" * 60)
        if conn_success:
            print("Next Steps:")
            print("  1. Run 'python manage.py migrate' to apply schema")
            print("  2. Run 'python scripts/migrate_to_neon.py' to transfer data")
            print("  3. Run 'python manage.py runserver' to test")
        else:
            print("Fix connection issues before proceeding")
        print("=" * 60)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()