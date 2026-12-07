# Google OAuth Setup - Complete Configuration

## ✅ Current Status

### Configuration Files Updated

1. **config/settings.py** - Allauth configuration added:
   - `django.contrib.sites` in INSTALLED_APPS
   - `allauth`, `allauth.account`, `allauth.socialaccount`, `allauth.socialaccount.providers.google`
   - Allauth middleware included
   - `SITE_ID = 1`
   - `ACCOUNT_LOGIN_METHODS = {"email"}`
   - `ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]`
   - `AUTHENTICATION_BACKENDS` includes allauth backend
   - `SOCIALACCOUNT_PROVIDERS` configured for Google

2. **templates/accounts/login.html** - Google OAuth button added:
   - URL: `google_login` → `/accounts/google/login/`
   - Inline SVG Google button with official blue colors
   - Two-column layout with branding, theme toggle, auth form, and visual showcase panel

3. **templates/accounts/signup.html** - Google OAuth button updated:
   - URL: `google_login` → `/accounts/google/login/`
   - Allauth handles both login and signup automatically
   - **Visually synchronized with login.html** - same two-column layout, gradient sidebar, and showcase panel
   - Uses Django allauth form iterator for dynamic field rendering

4. **config/urls.py** - Allauth URLs included:
   - `path("accounts/", include("allauth.urls"))`

5. **accounts/urls.py** - Social account URLs added:
   - `path("social/", include("allauth.socialaccount.urls"))`

6. **config/settings.local.json** - PostgreSQL database configured:
   - `ENGINE: django.db.backends.postgresql`
   - `HOST: ep-gentle-moon-a1b2c3d4.us-east-1.aws.neon.tech`
   - `_use_only_postgres: true` (SQLite not allowed)

### Database Configuration

- **PostgreSQL via Neon.tech** - PRIMARY DATABASE
- **Host**: ep-gentle-moon-a1b2c3d4.us-east-1.aws.neon.tech
- **Database**: ahms
- **User**: neon_user
- **SSL Mode**: require

### Database State

- **5 users** created (test users)
- **6 portfolios** with various assets
- **15 assets** across categories (Stocks, Bonds, Funds, Gold, Real Estate, Cash)
- **69 market price snapshots**

### SocialApp Created

- ✅ `SocialApp` record created in database
- Provider: google
- Associated with Site ID: 1 (localhost:8000)
- **Note**: Replace with real Google OAuth credentials when available

## ⚠️ Required: Google OAuth Credentials

To complete the Google OAuth setup, you need to:

### Step 1: Get Google OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Create/select a project
3. Enable OAuth 2.0 APIs (Google+ API or People API)
4. Create OAuth 2.0 credentials:
   - Application type: **Web application**
   - Authorized JavaScript origins:
     ```
     http://localhost:8000
     ```
   - Authorized redirect URIs:
     ```
     http://localhost:8000/accounts/google/login/callback/
     ```
5. Copy the Client ID and Client Secret

### Step 2: Update .env file

Replace placeholder values with actual credentials:

```bash
GOOGLE_CLIENT_ID=your_actual_client_id_here
GOOGLE_CLIENT_SECRET=your_actual_client_secret_here
```

### Step 3: Update SocialApp (Optional)

If you want to update the SocialApp with real credentials:

```bash
python scripts/create_google_socialapp.py
```

Or manually recreate with:

```bash
python -c "
import django, os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from allauth.socialaccount.models import SocialApp

app = SocialApp.objects.get(provider='google')
app.client_id = 'YOUR_REAL_CLIENT_ID'
app.secret = 'YOUR_REAL_CLIENT_SECRET'
app.save()
print('SocialApp updated with real credentials')
"
```

### Step 4: Test the OAuth Flow

1. Run the development server:
   ```bash
   python manage.py runserver
   ```

2. Navigate to: `http://localhost:8000/accounts/login/`

3. Click "Sign in with Google"

4. Complete authentication in Google

5. You should be redirected back and logged in

## 🔧 OAuth Flow Details

### Login Flow

1. User clicks "Sign in with Google" on `/accounts/login/`
2. Redirected to `/accounts/google/login/`
3. allauth redirects to Google OAuth
4. User authenticates with Google
5. Google redirects to `/accounts/google/login/callback/`
6. allauth logs user in or creates new account

### Signup Flow

1. User clicks "Sign in with Google" on `/accounts/signup/`
2. Redirected to `/accounts/google/login/`
3. For new users: allauth shows signup form pre-filled with Google data
4. User submits form
5. Allauth creates new account and logs user in

### Key URLs

| Name | URL | Purpose |
|------|-----|---------|
| google_login | /accounts/google/login/ | OAuth entry point |
| google_callback | /accounts/google/login/callback/ | OAuth callback |
| socialaccount_login_error | /accounts/social/login/error/ | Error page |
| socialaccount_login_cancelled | /accounts/social/login/cancelled/ | Cancelled flow |

## 📊 Database Summary

```
Users: 5
Portfolios: 6
Stocks: 2
Bonds: 2
Funds: 3
Gold: 3
Real Estate: 1
Cash Accounts: 3
Transactions: 69
Market Price Snapshots: 69
```

## 🚀 PostgreSQL Database Setup

The database is now configured for **PostgreSQL via Neon.tech ONLY**:

- SQLite has been removed from the configuration
- Database credentials stored in `config/settings.local.json`
- All migrations need to be applied to PostgreSQL

### Migrate Data (when PostgreSQL is ready):

```bash
# Export from SQLite (local file)
python manage.py dumpdata portfolio --natural-foreign --natural-primary --indent 2 > portfolio_data.json

# After connecting to PostgreSQL, import:
python manage.py loaddata portfolio_data.json

# Reset user passwords (they won't migrate with bcrypt hashes)
python manage.py createsuperuser  # Or use password reset
```

## 📋 Summary

1. ✅ Google OAuth fully configured in Django settings
2. ✅ Templates updated with Google login buttons
3. ✅ SocialApp record created in database
4. ✅ PostgreSQL via Neon.tech configured as PRIMARY database
5. ⚠️ **Google OAuth credentials needed** from Google Cloud Console
6. ⚠️ **Database migrations** need to be run on PostgreSQL