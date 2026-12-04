# Complete Neon.tech Setup for AHMS

## Overview
This document provides the complete database setup for migrating your AHMS application from SQLite to Neon.tech PostgreSQL.

## Current Database Status
- **446 records** across 20 models ready for migration
- All Django migrations applied (0001-0005)

## Required Actions

### 1. Get Neon Connection Details
Visit: https://console.neon.tech/app/org-round-bird-19601308/projects/projects

Copy from "Connection info" tab:
- **Host**: [your-host].neon.tech
- **Database**: ahms
- **Username**: neon_user  
- **Password**: [from Neon console]
- **Port**: 5432

### 2. Update Settings File
Edit `config/settings.local.json`:
```json
{
  "DATABASES": {
    "default": {
      "ENGINE": "django.db.backends.postgresql",
      "NAME": "ahms",
      "USER": "neon_user",
      "PASSWORD": "your_password_here",
      "HOST": "your-host.us-east-1.aws.neon.tech",
      "PORT": "5432",
      "OPTIONS": {
        "sslmode": "require",
        "connect_timeout": "10"
      }
    }
  }
}
```

### 3. Install PostgreSQL Driver
```bash
pip install psycopg2-binary
```

### 4. Run Migrations
```bash
python manage.py migrate
```

### 5. Export Data from SQLite (ON YOUR MACHINE)
```bash
# Create backup directory
mkdir -p db_backups

# Full database backup
cp db.sqlite3 db_backups/db.sqlite3.backup

# Export portfolio data (without user passwords)
python manage.py dumpdata portfolio --natural-foreign --natural-primary --indent 2 > db_backups/portfolio_data.json

# Export auth users (for reference only - passwords NOT migrated)
python manage.py dumpdata auth --natural-foreign --natural-primary --indent 2 --exclude auth.user > db_backups/auth_metadata.json
```

### 6. Verify Neon Deployment
Once `neon deploy` is run:
1. Check `.env.local` or `.env` for connection strings
2. Run: `python scripts/test_neon_connection.py`

### 7. Import Data to PostgreSQL
```bash
python manage.py loaddata db_backups/portfolio_data.json
```

### 8. Reset User Passwords
Users must reset passwords via:
- `/accounts/password_reset/`
- Or generate new password hashes and update directly

### 9. Test Application
```bash
python manage.py runserver
```

Test these endpoints after login:
- Dashboard: `/portfolio/dashboard/`
- Assets: `/portfolio/assets/`
- Sync: `/api/market/sync/`
- Prices: `/api/assets/{id}/prices/`

## Files Created for This Setup

| File | Purpose |
|------|---------|
| `config/settings.local.json` | PostgreSQL connection config |
| `scripts/test_neon_connection.py` | Connection verification |
| `scripts/migrate_to_neon.py` | Data migration helper |
| `reference/NEON_SETUP.md` | Quick setup guide |
| `reference/NEON_MIGRATION_MANUAL.md` | Detailed manual steps |
| `reference/DATABASE_SCHEMA.md` | Complete schema documentation |

## Next Steps After Neon Authentication

Once you've authenticated with Neon (via `npx neon@latest login` or API key):

1. Run: `npx neon@latest deploy`
2. Check for `.env.local` file with connection strings
3. Update `config/settings.local.json` with credentials
4. Run migrations and import data as above