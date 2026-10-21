# Google Classroom / Drive OAuth setup for Croix

1. Open Google Cloud Console and create/select a project.
2. Enable **Google Classroom API** and **Google Drive API**.
3. Open **Google Auth Platform** → **Branding / Audience** and configure the OAuth consent screen. During development use External + Testing and add your Google account as a test user.
4. Open **Google Auth Platform** → **Clients** → **Create Client** → **Web application**.
5. Add an authorized redirect URI that exactly matches Croix:

   `http://127.0.0.1:8000/api/v1/connected-apps/google/callback`

   If you use `localhost` instead of `127.0.0.1`, add that exact URI too. For production add your HTTPS backend callback, e.g. `https://api.example.com/api/v1/connected-apps/google/callback`.
6. Copy the Web client ID and client secret into `.env`:

```dotenv
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GOOGLE_OAUTH_REDIRECT_URL=http://127.0.0.1:8000/api/v1/connected-apps/google/callback
PUBLIC_WEB_URL=http://127.0.0.1:5173
```

7. Restart Croix and open **Learning Library → Connect Google Classroom**.
8. If Google says the app is unverified during testing, make sure your Google account is listed as a test user and that the requested Classroom/Drive scopes are enabled for the consent screen.

Never commit `GOOGLE_CLIENT_SECRET` or a downloaded client-secret JSON file.
