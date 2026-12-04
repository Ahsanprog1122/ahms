# Neon Environment Variables for AHMS

## Environment Variables Set by Neon

After running `neon deploy`, the following environment variables will be available:

### Database Connection
```bash
# DATABASE_URL - Primary connection string (recommended)
DATABASE_URL=postgresql://neon_user:password@host.neon.tech:5432/ahms?sslmode=require

# Or individual components:
NEON_DATABASE_HOST=your-host.us-east-1.aws.neon.tech
NEON_DATABASE_PORT=5432
NEON_DATABASE_NAME=ahms
NEON_DATABASE_USER=neon_user
NEON_DATABASE_PASSWORD=your_password
```

### Service URLs
```bash
# Real-time API endpoint
NEON_REALTIME_URL=https://your-project.neon-api-sink.com

# Functions endpoint
NEON_FUNCTIONS_URL=https://functions.your-project.neon.tech

# Auth endpoint (if using Neon Auth)
NEON_AUTH_URL=https://auth.neon.tech
```

### Project Metadata
```bash
NEON_PROJECT_ID=round-boat-96893952
NEON_ORG_ID=org-round-bird-19601308
NEON_BRANCH_NAME=production
```

---

## How Django Reads These

### Option 1: Using DATABASE_URL (Recommended)

Add to `config/settings.py`:
```python
import dj_database_url

DATABASES = {
    'default': dj_database_url.config(default='sqlite:///db.sqlite3')
}
```

Then install:
```bash
pip install dj-database-url
```

### Option 2: Using settings.local.json (Already Configured)

Your `config/settings.local.json` is set up to override SQLite:
```json
{
  "DATABASES": {
    "default": {
      "ENGINE": "django.db.backends.postgresql",
      "OPTIONS": {
        "sslmode": "require",
        "connect_timeout": "10"
      }
    }
  }
}
```

---

## Required Setup After Neon Deploy

1. **Install dependencies:**
```bash
pip install psycopg2-binary dj-database-url
```

2. **Create .env file from Neon vars:**
```bash
# Copy from .env.local if it exists, or create .env
echo "DATABASE_URL=$DATABASE_URL" >> .env
echo "SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(50))')" >> .env
```

3. **Run migrations:**
```bash
python manage.py migrate
```

4. **Verify connection:**
```bash
python scripts/test_neon_connection.py
```

---

## Environment Variables .env Template

Create `.env` in project root:

```bash
# Django Settings
SECRET_KEY=django-insecure-change-me-in-production-use-neon-generated-key
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com,testserver

# Database (override if using DATABASE_URL from Neon)
DATABASE_URL=postgresql://neon_user:password@host.neon.tech:5432/ahms?sslmode=require

# Base Currency
BASE_CURRENCY=PKR

# Market Data API Keys (update from Neon Secrets)
PSX_API_KEY=your_psx_api_key
MUFAP_API_KEY=your_mufap_api_key
SBP_FOREX_URL=https://your-sbp-endpoint

# Email (console for dev, SMTP for production)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

---

## Testing the Setup

After deployment, verify:

```bash
# 1. Check Django can connect
python manage.py dbshell -c "SELECT version();"

# 2. Run migration check
python manage.py check --deploy

# 3. Test server
python manage.py runserver
```

Expected output:
```
PostgreSQL: PostgreSQL 14.x on x86_64-pc-linux-gnu
Django Version: 6.1.3
Database: postgresql://neon_user:***@host.neon.tech:5432/ahms
```

---

## Troubleshooting

| Error | Cause | Solution |
|-------|-------|----------|
| `connection refused` | Wrong host/port | Check Neon Connection Info |
| `SSL error` | Missing sslmode | Add `?sslmode=require` to URL |
| `authentication failed` | Wrong password/user | Regenerate credentials in Neon |
| `database does not exist` | DB not created | Check Neon dashboard |
| `permission denied` | User lacks rights | Grant in Neon "Roles" tab |