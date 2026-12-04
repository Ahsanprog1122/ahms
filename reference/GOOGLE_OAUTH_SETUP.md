# Google OAuth Setup for AHMS

## Overview
This document provides step-by-step instructions to configure Google OAuth authentication for the AHMS application.

## Prerequisites
- Google Cloud account
- Your AHMS application running at a domain (localhost:8000 for development)

## Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Google+ API (or People API):
   - Navigate to **APIs & Services > Library**
   - Search for "Google+ API" or "People API"
   - Click **Enable**

## Step 2: Create OAuth 2.0 Credentials

1. Go to **APIs & Services > Credentials**
2. Click **Create Credentials > OAuth client ID**
3. Configure the consent screen:
   - Select **External** user type
   - Fill in required fields (App name, Developer contact information)
   - Save and continue

4. Create OAuth client ID:
   - Application type: **Web application**
   - Name: "AHMS Web App"
   - Authorized JavaScript origins:
     ```
     http://localhost:8000
     http://127.0.0.1:8000
     ```
   - For production, add your actual domain:
     ```
     https://yourdomain.com
     https://www.yourdomain.com
     ```

5. Copy the credentials:
   - **Client ID** → Add to `.env` as `GOOGLE_CLIENT_ID`
   - **Client Secret** → Add to `.env` as `GOOGLE_CLIENT_SECRET`

## Step 3: Update Environment Variables

Create or update your `.env` file at the project root:

```bash
# Google OAuth Configuration
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here

# Django Settings
SECRET_KEY=your_django_secret_key_here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1:8000,testserver

# Database (PostgreSQL via Neon - already configured if using Neon)
DATABASE_URL=postgresql://neon_user:password@host.neon.tech:5432/ahms?sslmode=require
```

## Step 4: Update Django Settings

Add the Google OAuth configuration to `config/settings.py`:

```python
# Add to the end of settings.py
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": [
            "profile",
            "email",
        ],
        "AUTH_PARAMS": {
            "access_type": "online",
        },
        "INIT_PARAMS": {
            "origin": "https://accounts.google.com",
        },
        "FIELDS": {
            "first_name": lambda data: data.get("given_name"),
            "last_name": lambda data: data.get("family_name"),
            "picture": lambda data: data.get("picture"),
        },
    }
}
```

## Step 5: Add Google Client ID to Settings

Add this to your `config/settings.py` to load Google credentials from environment:

```python
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "CLIENT_ID": os.environ.get("GOOGLE_CLIENT_ID", ""),
        "SCOPE": [
            "profile",
            "email",
        ],
        "AUTH_PARAMS": {
            "access_type": "online",
        },
    }
}
```

## Step 6: Add Login/Signup Buttons to Templates

Add Google login buttons to your authentication templates:

**In `templates/accounts/login.html`:**
```html
<!-- Other login form fields -->

<hr>
<h3>Or login with</h3>

<a href="{% url 'sociallogin_begin' 'google' %}" class="btn btn-google">
    <img src="{% static 'images/google-icon.svg' %}" alt="Google"> Sign in with Google
</a>

<!-- Add to portfolio/dashboard.html similarly -->
```

**In `templates/accounts/signup.html`:**
```html
<!-- Other signup form fields -->

<hr>
<h3>Or sign up with</h3>

<a href="{% url 'socialaccount_signup' 'google' %}" class="btn btn-google">
    <img src="{% static 'images/google-icon.svg' %}" alt="Google"> Sign up with Google
</a>
```

## Step 7: Add CSS for Google Button

**In `static/css/style.css`:**
```css
.btn-google {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 10px 20px;
    background-color: #4285f4;
    color: white;
    border-radius: 4px;
    text-decoration: none;
    font-weight: 500;
    border: none;
    cursor: pointer;
    transition: background-color 0.2s;
}

.btn-google:hover {
    background-color: #357ae8;
}

.btn-google img {
    width: 20px;
    height: 20px;
}
```

## Step 8: Test the Integration

1. Run your development server:
   ```bash
   python manage.py runserver
   ```

2. Navigate to `http://localhost:8000/accounts/login/`

3. Click "Sign in with Google"

4. Complete Google OAuth flow and verify you're logged in

5. Check the admin panel at `/admin/` to verify the user was created correctly:
   - User should appear in Django admin
   - User should have `verified` email status

## Step 9: Data Storage Verification

After Google login, verify that user data is stored correctly:

### User Data Stored in:
- `auth_user` table - Basic user info (email, name, etc.)
- `accounts_emailaddress` - Email verification status
- `socialaccount_socialaccount` - Google OAuth tokens and provider info
- User's portfolio data linked via `portfolio_portfolio.user_id`

### Verify Database Records:
```bash
# Check user was created
python manage.py dbshell -c "SELECT email FROM auth_user WHERE email LIKE '%google%';"

# Check social account was linked
python manage.py dbshell -c "SELECT * FROM socialaccount_socialaccount LIMIT 5;"
```

## Production Deployment Notes

1. **HTTPS Required**: Google OAuth requires HTTPS in production
2. **Domain Verification**: Add your production domain to authorized origins
3. **Secret Key**: Use a strong, unique `SECRET_KEY` in production
4. **Database**: Ensure Neon.tech PostgreSQL connection is working
5. **Email**: Configure a real email backend (SMTP) for password resets

## Troubleshooting

### Common Issues:

1. **"Social login is not configured for your site"**
   - Verify `SITE_ID = 1` in settings.py
   - Check Django Sites admin at `/admin/sites/site/` has ID 1 with correct domain

2. **"Redirect URI mismatch"**
   - Verify authorized JavaScript origins match your domain
   - Check that the URL matches exactly (with/without www, with protocol)

3. **"Google isn't configured for this application"**
   - Ensure Google+ API is enabled in Google Cloud Console
   - Wait a few minutes for API to propagate

4. **User not created after login**
   - Check `SOCIALACCOUNT_AUTO_SIGNUP = True` is set
   - Verify email verification is properly configured

## Database Schema for Authentication

The Google OAuth flow stores data in these tables:

```
auth_user
├── id
├── password (auto-generated)
├── email
├── first_name
├── last_name
└── date_joined

socialaccount_socialaccount
├── id
├── user_id (FK to auth_user.id)
├── provider ('google')
├── extra_data (JSON with Google profile data)
└── token (encrypted)

accounts_emailaddress
├── id
├── user_id (FK to auth_user.id)
├── email
├── verified (True after Google login)
└── primary
```

## Next Steps After Configuration

1. Test Google login with multiple accounts
2. Verify portfolio creation works after social login
3. Test account linking/unlinking
4. Set up email backend for production
5. Deploy to production with HTTPS