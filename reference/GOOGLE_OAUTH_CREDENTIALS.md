# Google OAuth Credentials Template

## Environment Variables

Add these to your `.env` file:

```bash
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here
```

## How to Get These Values

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable APIs:
   - Go to **APIs & Services > Library**
   - Enable **Google+ API** or **People API**
4. Create OAuth 2.0 credentials:
   - Go to **APIs & Services > Credentials**
   - Click **Create Credentials > OAuth client ID**
   - Application type: **Web application**
   - Authorized JavaScript origins:
     ```
     http://localhost:8000
     http://127.0.0.1:8000
     ```
   - For production, add:
     ```
     https://yourdomain.com
     https://www.yourdomain.com
     ```

5. Copy the Client ID and Client Secret after creation

## Configuration in Django

The credentials are automatically loaded from environment variables:
- `GOOGLE_CLIENT_ID` → Used by allauth Google provider
- Loaded via `os.getenv("GOOGLE_CLIENT_ID")` in `config/settings.py`

## Testing OAuth

After setting credentials, restart the Django server and navigate to:
- Login: `http://localhost:8000/accounts/login/`
- Signup: `http://localhost:8000/accounts/signup/`

Click "Sign in with Google" to test the OAuth flow.

## Troubleshooting

### "Google isn't configured for this application"
- Ensure Google+ API is enabled
- Wait a few minutes for API to propagate
- Check that Client ID matches exactly

### "Redirect URI mismatch"
- Verify authorized JavaScript origins match your domain
- Ensure the URL matches exactly (with/without www, with protocol)

### "GOOGLE_CLIENT_ID not set in environment"
- Add `GOOGLE_CLIENT_ID` to your `.env` file
- Or set it as an environment variable
- Restart Django server