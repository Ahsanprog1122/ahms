"""Django settings for AHMS project.

Loaded securely via python-dotenv and settings.local.json.
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file
load_dotenv(BASE_DIR / ".env")

# Quick-start development settings - unsuitable for production
SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-dev-fallback-key-ahms-system")

# Production mode detection
# When DEBUG env not set or Vercel sets DEBUG=False, use production defaults
_debug_env = os.getenv("DEBUG", "").lower()
if _debug_env in ("true", "1", "yes"):
    DEBUG = True
elif _debug_env == "false" or _debug_env == "":
    # Production mode (Vercel default or when DEBUG=False is set)
    DEBUG = False
else:
    DEBUG = _debug_env in ("true", "1", "yes")

# Vercel allows all hosts in production
if not DEBUG:
    ALLOWED_HOSTS = ["*"]
else:
    ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver,localhost:8000").split(",") if h.strip()]
    if "testserver" not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append("testserver")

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
    # Keep local Google OAuth on localhost:8000 when available
    "accounts.middleware.LocalOAuthHostMiddleware",
]

# Production: Add WhiteNoise for static files on Vercel
if not DEBUG:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
    STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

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
# SQLite is NOT allowed - must use PostgreSQL

# Try DATABASE_URL first (from .env or Neon deployment)
DATABASE_URL = os.getenv("DATABASE_URL", "")

if DATABASE_URL:
    import dj_database_url
    DATABASES = {
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=0)
    }
else:
    # Fallback to individual env vars
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("POSTGRES_DB", "ahms"),
            "USER": os.getenv("POSTGRES_USER", "neon_user"),
            "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
            "HOST": os.getenv("POSTGRES_HOST", "ep-gentle-moon-a1b2c3d4.us-east-1.aws.neon.tech"),
            "PORT": os.getenv("POSTGRES_PORT", "5432"),
            "OPTIONS": {
                "sslmode": "require",
                "connect_timeout": "10",
            }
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
STATICFILES_DIRS = [BASE_DIR / "static"]

# Production: static files root for WhiteNoise/Vercel
STATIC_ROOT = BASE_DIR / "staticfiles"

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
BASE_CURRENCY = os.getenv("BASE_CURRENCY", "PKR")

# Email backend (console for development/testing password reset)
# Production: Use environment variables for email config
if not DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
    EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
    EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
    DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "AHMS <noreply@ahms.local>")
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = "AHMS <noreply@ahms.local>"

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
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")

# Ensure CLIENT_ID is not empty for Google provider registration
# (empty string will cause auth to fail, which is the expected behavior)
if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    import warnings
    warnings.warn(
        "Google OAuth credentials not fully configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in your .env file. "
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
