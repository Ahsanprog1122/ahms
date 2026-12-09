"""Health check entry point for Vercel - minimal initialization test."""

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

def handler(environ, start_response):
    """Simple health check - no Django initialization required."""
    status = '200 OK'

    # Check if environment variables are set
    secret_key = os.environ.get('DJANGO_SETTINGS_MODULE', 'not set') != 'config.settings_production'

    health_data = {
        'status': 'ok',
        'message': 'Vercel function is running',
        'environment': {
            'DJANGO_SETTINGS_MODULE': os.environ.get('DJANGO_SETTINGS_MODULE', 'not set'),
            'SECRET_KEY_SET': bool(os.environ.get('SECRET_KEY')),
            'DATABASE_URL_SET': bool(os.environ.get('DATABASE_URL')),
        }
    }

    response_body = json.dumps(health_data, indent=2).encode('utf-8')

    response_headers = [
        ('Content-Type', 'application/json'),
        ('Content-Length', str(len(response_body)))
    ]
    start_response(status, response_headers)
    return [response_body]