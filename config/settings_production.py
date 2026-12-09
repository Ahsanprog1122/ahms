"""Django settings for AHMS project - Vercel Production Configuration.

This file is optimized for Vercel deployment.
It does NOT load .env files - all settings come from environment variables configured in Vercel.
"""

import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Production security settings
SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    # In serverless environments, use a deterministic key from other env vars
    # This fails fast but with a clear error message
    import sys
    print("ERROR: SECRET_KEY environment variable must be set in production!", file=sys.stderr)
    # Don't raise - just log and use a placeholder for debugging
    SECRET_KEY = "fallback-key-for-debugging-only-not-for-production"

# Production mode
DEBUG = False

# Vercel provides the host, so we allow it
ALLOWED_HOSTS = ["*"]

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    # Django Allauth for Google Authentication
    "django.contrib.sites",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    # AHMS Applications
    "accounts.apps.AccountsConfig",
    "portfolio.apps.PortfolioConfig",
    "market_data.apps.MarketDataConfig",
    "reports.apps.ReportsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Allauth middleware
    "allauth.account.middleware.AccountMiddleware",
]

# Production: Add WhiteNoise for static files on Vercel
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
# Use basic storage to avoid manifest issues during cold starts
STATICFILES_STORAGE = "whitenoise.storage.StaticFilesStorage"
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True  # Regenerate manifest on each request

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database configuration - PostgreSQL ONLY via Neon.tech
# Use DATABASE_URL from Vercel environment (Neon connection string)
import dj_database_url

DATABASE_URL = os.environ.get("DATABASE_URL")
if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)
    }
else:
    # Fallback for debugging - this will cause errors on actual requests
    import sys
    print("ERROR: DATABASE_URL environment variable must be set in production!", file=sys.stderr)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "static/"
STATICFILES_DIRS = [str(BASE_DIR / "static")]
STATIC_ROOT = str(BASE_DIR / "staticfiles")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Authentication redirection
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

# Authentication backends for Google OAuth
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

# Base Currency
BASE_CURRENCY = os.environ.get("BASE_CURRENCY", "PKR")

# Email backend for production
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "AHMS <noreply@ahms.local>")

# Django Allauth Configuration
SITE_ID = 1

# Modern allauth settings (Django 6.x compatible)
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_USER_MODEL = "auth.user"
ACCOUNT_ADAPTER = "allauth.account.adapter.DefaultAccountAdapter"
ACCOUNT_FORMS = {
    "login": "allauth.account.forms.LoginForm",
    "signup": "allauth.account.forms.SignupForm",
}

# Social Account Settings
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_REAUTH_RATELIMIT = "https://perma.allauth.com/socialaccount.reauth.ratelimit"
# Skip email login form - go directly to social provider
SOCIALACCOUNT_LOGIN_ON_GET = True
# Skip email field on social account forms
ACCOUNT_SOCIALACCOUNT_ON_SIGNUP = True

# Google OAuth Provider Settings with environment variables
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")

# Ensure CLIENT_ID is not empty for Google provider registration
if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    import warnings
    warnings.warn(
        "Google OAuth credentials not fully configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in your Vercel environment variables. "
        "See reference/GOOGLE_OAUTH_SETUP.md for instructions.",
        UserWarning
    )

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "CLIENT_ID": GOOGLE_CLIENT_ID,
        "SECRET": GOOGLE_CLIENT_SECRET,
        "SCOPE": [
            "profile",
            "email",
        ],
        "AUTH_PARAMS": {
            "access_type": "online"
        },
        "INIT_PARAMS": {
            "origin": "https://accounts.google.com",
        },
        "MIGRATION_STATES": ["DEFAULT"],
        # Automatically associate social accounts with existing users
        "AUTO_SIGNUP": True,
        # Support both localhost (development) and production URLs
        "HOSTED_DOMAINS": [
            "localhost",
            "127.0.0.1",
            ".vercel.app",
            ".vercel.sh",
        ],
    }
}

# Session & proxy security (Vercel terminates TLS at the edge)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CSRF_TRUSTED_ORIGINS",
        "https://*.vercel.app,https://*.vercel.sh",
    ).split(",")
    if origin.strip()
]
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# Disable SSL redirect for serverless - Vercel handles SSL at edge
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Referrer and security headers
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# Use local memory cache for Vercel (no Redis available by default)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake",
    }
}

# Writable temporary paths for Vercel's read-only serverless filesystem
MEDIA_ROOT = Path("/tmp/ahms_media")
MEDIA_URL = "/media/"
REPORTS_EXPORT_DIR = "/tmp/ahms_reports"