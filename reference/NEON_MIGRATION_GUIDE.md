# Neon.tech PostgreSQL Setup & Data Migration Guide

## Current Database Status

Your AHMS system currently has **SQLite** data:
- **205 total records** across all tables
- **6 Portfolios**, **15 Assets** (2 Stocks, 2 Bonds, 3 Funds, 3 Cash Accounts, 3 Gold, 1 Real Estate)
- **69 Market Price Snapshots** (append-only price history)
- **127 Sync Job Logs** (market synchronization history)

## Step-by-Step Migration Instructions

### Step 1: Get Neon Connection Details

1. Go to: https://console.neon.tech/app/org-round-bird-19601308/projects/projects
2. Select your database
3. Copy these values from the "Connection info" tab:
   - **Host** (e.g., `ep-gentle-moon-xxx.us-east-1.aws.neon.tech`)
   - **Database name**
   - **Username**
   - **Password**
   - **Port** (usually 5432)

### Step 2: Update Configuration

Edit `config/settings.local.json` with your actual Neon credentials:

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

### Step 3: Install PostgreSQL Dependencies

```bash
pip install psycopg2-binary
```

### Step 4: Run Database Migrations

```bash
# Generate migrations if needed (new models added since last migration)
python manage.py makemigrations

# Apply migrations to PostgreSQL
python manage.py migrate
```

### Step 5: Migrate Existing Data

Two options available:

**Option A: Using the migration script (recommended)**
```bash
python scripts/migrate_to_neon.py
```

**Option B: Manual migration with data dump/restore**
```bash
# Export SQLite data to JSON
python manage.py dumpdata --natural-authenticator --natural-foreign --indent 2 > db_backup.json

# Update settings to PostgreSQL
# Then restore to PostgreSQL
python manage.py loaddata db_backup.json
```

### Step 6: Verify Migration

```bash
# Check data integrity
python manage.py shell -c "
from django.apps import apps
print('Verifying migrated data:')
for model in apps.get_models():
    count = model.objects.count()
    if count > 0:
        print(f'  {model._meta.label}: {count} records')
"
```

### Step 7: Test Application

```bash
# Stop any running servers first
# Then restart
python manage.py runserver
```

## Connection Troubleshooting

| Error | Solution |
|-------|----------|
| `connection refused` | Verify host is correct, port 5432 |
| `SSL error` | Ensure `sslmode=require` in options |
| `authentication failed` | Double-check username/password |
| `database does not exist` | Create database in Neon console |
| `psycopg2 not found` | Run `pip install psycopg2-binary` |

## Neon-Specific Notes

- **SSL Required**: Neon requires `sslmode=require` - already configured
- **Connection Pooling**: Neon supports connection pooling for production
- **Read Replicas**: Use read-only hosts for analytics queries
- **Timeouts**: Adjust `connect_timeout` as needed

## Environment Variables Option

If you prefer environment variables, add to `.env`:

```bash
DATABASE_URL=postgresql://username:password@host.neon.tech:5432/dbname?sslmode=require
```

## Backup Before Migration

It's highly recommended to backup your SQLite data first:

```bash
# Copy SQLite database
cp db.sqlite3 db.sqlite3.backup

# Or export as JSON
python manage.py dumpdata --natural-authenticator --natural-foreign > db_backup.json
```

## Need Help?

- Neon Console: https://console.neon.tech/app/org-round-bird-19601308/projects/projects
- Neon Docs: https://neon.tech/docs
- Django PostgreSQL Guide: https://docs.djangoproject.com/en/stable/topics/db/connections/