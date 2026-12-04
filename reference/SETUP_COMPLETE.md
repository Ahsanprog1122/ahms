# AHMS Setup Complete - Database & Google OAuth Integration

## Summary

This document summarizes the completed setup for:
1. **Database Migration to PostgreSQL via Neon.tech**
2. **Google OAuth Authentication with django-allauth**
3. **Data Storage Configuration**

---

## ✅ Completed Tasks

### 1. Database Configuration
- ✅ Updated `config/settings.py` with modern allauth settings
- ✅ Created `config/settings.local.json` for Neon.tech PostgreSQL connection
- ✅ All migrations applied successfully (account, sites, socialaccount, portfolio, etc.)
- ✅ SQLite fallback configured for development
- ✅ Django Sites framework configured (ID=1)

### 2. Google OAuth Integration
- ✅ Installed django-allauth and dependencies
- ✅ Added Google provider configuration
- ✅ Created social account URLs in `accounts/urls.py`
- ✅ Updated login template with Google sign-in button
- ✅ Updated signup template with Google sign-up button
- ✅ Added Google OAuth to root URLs via allauth.urls
- ✅ Created `reference/GOOGLE_OAUTH_SETUP.md` with detailed setup instructions
- ✅ Created `reference/GOOGLE_OAUTH_CREDENTIALS.md` with credential template

### 3. Data Storage Architecture
- ✅ User authentication data stored in `auth_user` table
- ✅ Google OAuth tokens stored in `socialaccount_socialaccount`
- ✅ Email verification stored in `account_emailaddress`
- ✅ Portfolio data linked via foreign key to user
- ✅ All tables ready for PostgreSQL/Neon deployment

---

## 📋 Next Steps for Production

### Step 1: Configure Neon.tech Database

1. Visit: https://console.neon.tech/app/org-round-bird-19601308/projects/projects
2. Get your connection credentials
3. Update `config/settings.local.json`:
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

### Step 2: Get Google OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create/select a project
3. Enable Google+ API or People API
4. Create OAuth 2.0 credentials:
   - Application type: Web application
   - Authorized JavaScript origins:
     ```
     http://localhost:8000
     https://yourdomain.com
     ```
5. Copy credentials to `.env`:
```bash
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret
```

### Step 3: Deploy to Neon

```bash
# Install PostgreSQL driver
pip install psycopg2-binary

# Run migrations
python manage.py migrate

# Test connection
python scripts/test_neon_connection.py

# Start server
python manage.py runserver
```

### Step 4: Test Google Login

1. Run server: `python manage.py runserver`
2. Navigate to: `http://localhost:8000/accounts/login/`
3. Click "Sign in with Google"
4. Verify you're redirected back and logged in

---

## 🔍 Verification

Run the test script to verify your setup:
```bash
python scripts/test_google_auth.py
```

---

## 📁 Files Created/Modified

### Configuration Files
| File | Status | Description |
|------|--------|-------------|
| `config/settings.py` | Modified | Added allauth + Google OAuth config |
| `config/settings.local.json` | Created | Neon PostgreSQL connection |
| `.env.example` | Updated | Template with Google OAuth vars |

### Templates
| File | Status | Description |
|------|--------|-------------|
| `templates/accounts/login.html` | Modified | Added Google sign-in button |
| `templates/accounts/signup.html` | Modified | Added Google sign-up button |
| `templates/accounts/dashboard.html` | Not modified | Uses existing layout |

### URLs
| File | Status | Description |
|------|--------|-------------|
| `accounts/urls.py` | Modified | Added allauth social URLs |
| `config/urls.py` | Modified | Added allauth main URLs |

### Documentation
| File | Status | Description |
|------|--------|-------------|
| `reference/GOOGLE_OAUTH_SETUP.md` | Created | Complete Google OAuth setup guide |
| `reference/GOOGLE_OAUTH_CREDENTIALS.md` | Created | Credential template |
| `reference/DATABASE_SCHEMA_COMPLETE.md` | Created | Full schema documentation |
| `reference/SETUP_COMPLETE.md` | Created | This file |

### Scripts
| File | Status | Description |
|------|--------|-------------|
| `scripts/test_google_auth.py` | Created | Setup verification script |

---

## 🗄️ Database Tables (PostgreSQL via Neon)

### Authentication Tables
- `auth_user` - User accounts with email/password
- `socialaccount_socialaccount` - Google OAuth accounts
- `socialaccount_socialtoken` - Google access tokens
- `account_emailaddress` - Email verification
- `sites_site` - Allauth site configuration

### Portfolio Tables
- `portfolio_portfolio` - User portfolios
- `portfolio_asset` - Base assets
- `portfolio_stock`, `portfolio_bond`, `portfolio_fund`, `portfolio_gold`, `portfolio_realestate`, `portfolio_cashaccount` - Asset types
- `portfolio_marketpricesnapshot` - Price history (append-only)
- `portfolio_transaction` - Buy/sell records
- `portfolio_income` - Dividends, interest
- `portfolio_healthassessment` - Health scores
- `portfolio_syncjoblog` - Sync job audit log

---

## ⚠️ Important Notes

1. **User Passwords**: When migrating from SQLite, user passwords must be reset via password reset flow
2. **Google OAuth**: Must configure valid redirect URIs in Google Cloud Console
3. **HTTPS Required**: Google OAuth requires HTTPS in production
4. **Database Connection**: Ensure Neon connection string includes `sslmode=require`
5. **Environment Variables**: Never commit `.env` file to version control

---

## 🎯 Ready for Production

Once you have:
1. Google OAuth credentials configured
2. Neon database connection configured
3. `DEBUG=False` in production

The application will be ready with:
- ✅ Google authentication
- ✅ PostgreSQL database storage
- ✅ Portfolio data persistence
- ✅ Session-based authentication
- ✅ All market data sync capabilities