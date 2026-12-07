"""Vercel server entry point for Django AHMS project.

This is a minimal entry point that works with Vercel's Python serverless functions.
Django is initialized lazily on first request to speed up cold starts.
"""

import os
import sys
import json
import logging

# Configure logging for Vercel
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Get the project root directory
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Add project root to Python path
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# ALWAYS use production settings for Vercel deployment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings_production')

# Lazy-load Django application
_django_application = None

def get_django_application():
    """Lazily load Django application on first request."""
    global _django_application
    if _django_application is None:
        try:
            from django.core.wsgi import get_wsgi_application
            _django_application = get_wsgi_application()
            logger.info("Django WSGI application loaded successfully")
        except Exception as e:
            import traceback
            logger.error(f"Failed to load Django application: {e}")
            logger.error(traceback.format_exc())
            _django_application = None
            raise
    return _django_application


def application(environ, start_response):
    """WSGI application that lazily initializes Django."""
    try:
        django_app = get_django_application()
        return django_app(environ, start_response)
    except Exception as e:
        import traceback
        error_msg = str(e)
        logger.error(f"Request failed: {error_msg}")
        logger.error(traceback.format_exc())

        status = '500 Internal Server Error'
        response_body = json.dumps({
            'error': 'Django application failed to load',
            'details': error_msg,
            'debug': 'Check Vercel logs for traceback'
        }).encode('utf-8')

        response_headers = [
            ('Content-Type', 'application/json'),
            ('Content-Length', str(len(response_body)))
        ]
        start_response(status, response_headers)
        return [response_body]