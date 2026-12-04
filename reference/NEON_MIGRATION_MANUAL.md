# Neon.tech Migration - Manual Instructions

## Database Data Summary

Your current SQLite database contains: **446 records** across 20 models:

### Core Portfolio Data
- **Portfolios**: 6 records
- **Assets**: 15 records (2 Stocks, 2 Bonds, 3 Funds, 3 Cash Accounts, 3 Gold, 1 Real Estate)
- **Valuations**: 14 records
- **Transactions**: (to check)
- **Incomes**: (to check)
- **Health Assessments**: 6 records
- **Financial Reports**: 6 records

### Market Data Synchronization
- **Market Data Providers**: 8 providers (PSX, MUFAP, Gold, Forex, Bonds, Real Estate, Manual)
- **Asset Price Mappings**: 15 mappings
- **Market Price Snapshots**: 69 append-only price records
- **Daily Valuations**: 6 daily P&L snapshots
- **Daily Asset Valuations**: 11 records
- **Price Alerts**: (to check)
- **Sync Job Logs**: 127 records (sync history)

### Django Core Data
- **Users**: 5 user accounts (PASSWORD DATA NOT MIGRATED)
- **Permissions**: 112 permission records
- **Content Types**: 28 records
- **Sessions**: 10 active sessions

## Step 1: Create SQLite Backup

**ON YOUR LOCAL MACHINE** (not in this session):

```bash
# Create a full backup
cp db.sqlite3 db.sqlite3.backup

# Or export as JSON (safer for migration)
python manage.py dumpdata --natural-foreign --natural-primary --indent 2 > db_backup.json

# Also backup the .env file
cp .env .env.backup
```

## Step 2: Get Neon Connection Details

1. Go to: https://console.neon.tech/app/org-round-bird-19601308/projects/projects
2. Select your database
3. Copy these values:
   - **Host** (e.g., `ep-gentle-moon-xxx.us-east-1.aws.neon.tech`)
   - **Database name**
   - **Username**
   - **Password**
   - **Port** (5432)

## Step 3: Update settings.local.json

Replace the placeholder values in `config/settings.local.json`:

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

## Step 4: Install PostgreSQL Driver

```bash
pip install psycopg2-binary
```

## Step 5: Apply Migrations to Neon

```bash
# Apply Django migrations to create the schema
python manage.py migrate

# Verify migrations were applied
python manage.py showmigrations portfolio
```

## Step 6: Import Data to PostgreSQL

**IMPORTANT**: User passwords should NOT be migrated for security.

```bash
# Option A: Load data via Django (recommended for production)
python manage.py loaddata exports/portfolio_data.json

# Option B: Using pg_dump/pg_restore if you have PostgreSQL tools
pg_restore --verbose --clean --no-acl --no-owner -h YOUR_HOST -U YOUR_USER -d YOUR_DB db_backup.dump
```

## Step 7: Reset User Passwords

After migration, users will need to reset their passwords:

```bash
# Generate a password reset link for each user
python manage.py shell -c "
from django.contrib.auth.models import User
from django.core.management import call_command
for u in User.objects.all():
    print(f'User: {u.username} - Email: {u.email}')
    call_command('django_createsuperuser', '--username', u.username, '--email', u.email, interactive=False)
"
```

Or have users use the password reset flow.

## Step 8: Test the Application

```bash
# Run development server
python manage.py runserver

# Verify all pages work:
# - Login page: /accounts/login/
# - Dashboard: /portfolio/dashboard/
# - Assets: /portfolio/assets/
# - Price sync: /api/market/sync/
# - Price history: /api/assets/1/prices/
# - Market prices: /api/market/latest/
```

## Step 9: Verify Data Integrity

```bash
# Check data counts match
python manage.py shell -c "
from portfolio.models import *
from django.contrib.auth.models import User
print('Verification:')
print(f'  Portfolios: {Portfolio.objects.count()}')
print(f'  Assets: {Asset.objects.count()}')
print(f'  Price Snapshots: {MarketPriceSnapshot.objects.count()}')
print(f'  Sync Logs: {SyncJobLog.objects.count()}')
print(f'  Users: {User.objects.count()}')
"
```

## Step 10: Update .env File

After Neon deploys, copy the environment variables from `.env.local` (or `.env`) to your `.env` file:

```bash
# If .env.local exists
cat .env.local >> .env

# Or review the connection info in Neon console
```

## What You'll Need to Provide/Run

1. **Run locally**: Create the SQLite backup
2. **Run in terminal**: Update `config/settings.local.json` with your Neon credentials
3. **Run in terminal**: `pip install psycopg2-binary && python manage.py migrate`
4. **Run in terminal**: Import data (you'll need to run the loaddata command)
5. **Test**: Verify the app works with PostgreSQL

---

## Quick Start Commands

Once you have your Neon credentials, run these commands:

```bash
# 1. Install PostgreSQL support
pip install psycopg2-binary

# 2. Update config/settings.local.json with your Neon credentials
#    (Edit the file with your actual host, username, password, database name)

# 3. Apply migrations
python manage.py migrate

# 4. Test connection
python scripts/test_neon_connection.py

# 5. Import data (if you have a backup)
# python manage.py loaddata db_backup.json
```