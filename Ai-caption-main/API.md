# Captionly AI API

Base URL: `/api`

## Auth

- `POST /auth/signup/` `{ username, email, password, referral_code? }`
- `POST /auth/login/` `{ username, password }`
- `POST /auth/google/` `{ id_token }`
- `POST /auth/refresh/` `{ refresh }`
- `POST /auth/forgot-password/` `{ email }`
- `POST /auth/reset-password/` `{ token, password }`
- `POST /auth/verify-email/` `{ token }`
- `GET /auth/me/`

Authenticated endpoints use `Authorization: Bearer <access_token>`.

### Google OAuth local setup

For local development, the frontend usually runs at `http://127.0.0.1:5173`.
If Vite starts on another port, such as `http://127.0.0.1:5174`, use that
exact origin in the Google Cloud Console too.
In Google Cloud Console, open your OAuth 2.0 Client ID and add this exact value
under **Authorized JavaScript origins**:

- `http://127.0.0.1:5173`
- `http://127.0.0.1:5174`

If you open the app as `http://localhost:5173` instead, add that origin too or
use the configured Vite URL above. Google treats `localhost` and `127.0.0.1` as
different origins.

## Captions

- `GET /caption-options/`
- `POST /generate-caption/` multipart: `media`, `tone`, `length`, `platform`, `language`, `emoji_level`
- `GET /history/?q=&platform=&tone=&language=`
- `PATCH /history/<id>/` `{ caption }`
- `DELETE /history/<id>/`

## AI Tools

- `POST /ai/hashtags/` `{ topic, tone, platform, language, emoji_level }`
- `POST /ai/bio/`
- `POST /ai/hook/`
- `POST /ai/cta/`

## Billing

- `GET /plans/`
- `POST /payments/create-order/` `{ plan }`
- `POST /payments/verify/` Razorpay checkout payload
- `GET /payments/history/`
- `GET /subscription/`
- `DELETE /subscription/`

## SaaS

- `GET|POST /workspaces/`
- `GET /referrals/`
- `GET|POST /api-keys/`
- `GET /analytics/` staff only

## Public API

Use `X-Captionly-Key: cap_...`.

- `POST /public/generate-caption/` multipart caption generation
