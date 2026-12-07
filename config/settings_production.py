"""Django settings for AHMS project - Vercel Production Configuration.

This file is optimized for Vercel deployment with proper security settings.
For local development, use the standard settings.py which loads from .env.
"""

from .settings import *  # noqa: F401, F403
import dj_database_url

# Production security settings
DEBUG = False

# Vercel provides the host, so we allow it
ALLOWED_HOSTS = ["*"]

# Use DATABASE_URL from Vercel environment (Neon connection string)
DATABASES = {
    "default": dj_database_url.parse(os.getenv("DATABASE_URL"), conn_max_age=600)
}

# Static files for Vercel
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# Add WhiteNoise middleware for static files
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

# Production email backend
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# Session security
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Referrer and security headers
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Whitenoise static file handling
STATICFILES_DIRS = [
    BASE_DIR / "static",
]
STATIC_URL = "/static/"

# Use local memory cache for Vercel (no Redis available by default)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake",
    }
}

# File uploads directory
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"