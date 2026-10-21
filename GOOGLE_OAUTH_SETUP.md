# Google Classroom / Drive connector

Create a Google Cloud OAuth Web Application with Classroom/Drive API access and the minimal requested read scopes. Add the **exact** backend callback URL. For local development:

```dotenv
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_OAUTH_REDIRECT_URL=http://127.0.0.1:8000/api/v1/connected-apps/google/callback
PUBLIC_WEB_URL=http://127.0.0.1:5173
```

Use real values only in your private `.env` or deployment secret manager. Configure test users while Google's consent screen is in testing. Restart the API. Select Auto/Prefer Local when authorizing; Offline Only blocks the connector. In Library, choose Connect Google, authorize your own account, load courses/materials and import permitted Drive files.

The start route creates signed expiring state, stores a single-use encrypted PKCE verifier, and sets an HttpOnly browser-binding cookie. The callback checks all three before exchanging the code with its verifier. Encrypted access/refresh tokens are stored per owner. Refresh is supported. Disconnect removes local credentials and attempts Google revocation; if the remote service is unavailable, remove access in your Google account too.

A mocked regression test verifies challenge generation and rejects a callback lacking the bound cookie before a token exchange. Real consent, Classroom permissions, Drive exports, token refresh and revocation require your Google project/account and were not live-tested here. OAuth must start and finish in the same browser. The Android deep-link/system-browser version remains a known limitation.

Relevant APIs: <https://developers.google.com/identity/protocols/oauth2/web-server>, <https://developers.google.com/classroom>, <https://developers.google.com/drive/api>.
