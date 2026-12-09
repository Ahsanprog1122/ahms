"""Vercel API entry point for Django AHMS project.

This is the main entry point for the Django application on Vercel.
It handles errors gracefully and provides debugging information.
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

# Try to load Django application
try:
    from django.core.wsgi import get_wsgi_application
    application = get_wsgi_application()
    logger.info("Django WSGI application loaded successfully")
except Exception as e:
    import traceback
    logger.error(f"Failed to load Django application: {e}")
    logger.error(traceback.format_exc())

    # Create a fallback handler that reports the error
    def application(environ, start_response):
        """Fallback application when Django fails to load."""
        error_msg = str(e)
        logger.error(f"Django load error: {error_msg}")

        status = '500 Internal Server Error'
        response_body = json.dumps({
            'error': 'Django application failed to load',
            'details': error_msg,
            'debug': 'Check Vercel logs for traceback'
        }, indent=2).encode('utf-8')

        response_headers = [
            ('Content-Type', 'application/json'),
            ('Content-Length', str(len(response_body)))
        ]
        start_response(status, response_headers)
        return [response_body]