"""Vercel server entry point for Django AHMS project."""

import os
import sys

# Ensure the project root is in the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set Django settings module - prefer production settings unless DEBUG=true
if os.getenv("DEBUG", "").lower() == "true":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
else:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings_production")

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
app = application
