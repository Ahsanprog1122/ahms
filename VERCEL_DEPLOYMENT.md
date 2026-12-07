# Vercel Deployment Guide for AHMS

This document provides instructions for deploying the AHMS Django application to Vercel.

## Prerequisites

1. **Vercel Account** - Sign up at [vercel.com](https://vercel.com)
2. **Neon Database** - Your PostgreSQL database connection string
3. **Google OAuth Credentials** - OAuth 2.0 client ID and secret

## Environment Variables

Set the following environment variables in Vercel:

| Variable | Description | Required |
|----------|-------------|----------|
| `SECRET_KEY` | Django secret key (generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"` | Yes |
| `DATABASE_URL` | Neon PostgreSQL connection string | Yes |
| `GOOGLE_CLIENT_ID` | Google OAuth 2.0 Client ID | Yes |
| `GOOGLE_CLIENT_SECRET` | Google OAuth 2.0 Client Secret | Yes |
| `DEBUG` | Set to `False` for production | Yes |
| `BASE_CURRENCY` | Default currency (default: PKR) | No |

## Google OAuth Configuration

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Navigate to APIs & Services > Credentials
3. Add these redirect URIs to your OAuth 2.0 Client:
   - `https://your-app.vercel.app/accounts/google/login/callback/`
   - `http://localhost:8000/accounts/google/login/callback/` (for local development)

## Deployment Steps

1. Install Vercel CLI:
   ```bash
   npm install -g vercel
   ```

2. Login to Vercel:
   ```bash
   vercel login
   ```

3. Deploy:
   ```bash
   # First deployment
   vercel

   # Subsequent deployments
   vercel --prod
   ```

4. Set environment variables in Vercel dashboard:
   - Go to your project > Settings > Environment Variables
   - Add all the variables listed above

## File Structure

```
AHMS/
├── api/index.py           # Vercel entry point
├── config/
│   ├── settings.py        # Django settings (production-ready)
│   └── wsgi.py           # WSGI application
├── static/                # Static assets
├── templates/             # Django templates
├── vercel.json            # Vercel configuration
└── requirements.txt       # Python dependencies
```

## Notes

- **Static Files**: Vercel handles static files via WhiteNoise
- **Media Files**: Currently not configured for Vercel (requires S3/bucket storage for production)
- **Background Tasks**: Not supported in Vercel serverless functions

## Troubleshooting

### Debug Mode Disabled
If you see Django's debug page, add `DEBUG=True` temporarily to test.

### Static Files Not Loading
Ensure `whitenoise` is in `requirements.txt` and middleware is configured.

### Database Connection Issues
Verify your `DATABASE_URL` is correctly formatted for Neon:
```
postgresql://user:password@host:5432/database?sslmode=require
```