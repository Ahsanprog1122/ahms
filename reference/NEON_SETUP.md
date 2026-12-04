# Neon.tech PostgreSQL Setup Guide

## Connection Details

Based on your Neon.tech organization: **org-round-bird-19601308**

### Step 1: Get Connection Details

1. Go to: https://console.neon.tech/app/org-round-bird-19601308/projects/projects
2. Select your database
3. Click "Connection info" tab
4. Copy the connection string or individual parameters

### Step 2: Update Configuration

Edit `config/settings.local.json`:

```json
{
  "DATABASES": {
    "default": {
      "ENGINE": "django.db.backends.postgresql",
      "NAME": "ahms",
      "USER": "neon_user",
      "PASSWORD": "your_password_from_neon",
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

### Step 3: Run Migrations

```bash
python manage.py migrate
```

### Step 4: Migrate Existing Data (Optional)

If you have existing SQLite data:

```bash
python scripts/migrate_to_neon.py
```

## Connection String Format

```
postgresql://username:password@host.neon.tech:5432/database_name?sslmode=require
```

## Common Connection Strings

| Purpose | Value |
|---------|-------|
| **Development** | `postgresql://neon_user:pwd@host.dev.neon.tech:5432/ahms_dev?sslmode=require` |
| **Production** | `postgresql://neon_user:pwd@host.neon.tech:5432/ahms?sslmode=require` |

## Neon-Specific Notes

- **SSL Required**: Neon requires SSL by default (`sslmode=require`)
- **Connection Pooling**: Neon supports connection pooling - use `?pool_mode=require` for production
- **Read Replicas**: Use read-only hosts for analytics queries
- **Timeouts**: Set `connect_timeout=30` for production

## Environment Variables Option

Alternatively, you can use a `DATABASE_URL` environment variable:

```bash
# In .env file
DATABASE_URL=postgresql://username:password@host.neon.tech:5432/dbname?sslmode=require
```

Then update `config/settings.py` to parse this URL (requires `dj-database-url` package).

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "connection refused" | Check host is correct, port 5432 |
| "SSL error" | Ensure sslmode=require |
| "authentication failed" | Verify username/password |
| "database does not exist" | Create database in Neon console |