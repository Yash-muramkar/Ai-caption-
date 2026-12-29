# AI Caption Generator

AI Caption Generator is a full-stack app for generating and managing social media captions. The frontend is built with React and Vite, and the backend uses Django with SQLite.

## Features

- Generate captions from uploaded media with platform, tone, language, length, and emoji options.
- Manage caption history and use AI helpers for hashtags, bios, hooks, and calls to action.
- Sign up, log in, verify email, and manage subscriptions and API keys.
- Django REST endpoints documented in [API.md](API.md).

## Requirements

- Python 3.12 recommended (the Dockerfile uses Python 3.12).
- Node.js 22 recommended (the Docker Compose frontend uses Node 22).
- Windows PowerShell, macOS, or Linux terminal.

## Run Locally on Windows

Run backend commands from the project folder that contains `manage.py`. If you cloned this repository into `Ai-caption-generator`, that folder is the project root.

### 1. Configure the backend

Open PowerShell in the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

Edit `.env` for local development. Set these values (and retain any provider credentials you already have):

```dotenv
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
FRONTEND_URL=http://127.0.0.1:5173
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:5173
CORS_ALLOWED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
SECURE_HSTS_SECONDS=0
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

Install dependencies and start Django:

```powershell
python -m pip install -r requirements.txt
python -m pip install openai
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

The backend runs at <http://127.0.0.1:8000>. The `openai` install is currently needed because the backend imports the OpenAI-compatible client, but `openai` is not listed in `requirements.txt` yet.

### 2. Configure and start the frontend

Open a second PowerShell terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` and `/media` requests to Django on port 8000, so leave `VITE_API_BASE_URL` empty for local development.

If you use Google sign-in, set `VITE_GOOGLE_CLIENT_ID` in `frontend/.env` and configure `http://127.0.0.1:5173` as an authorized JavaScript origin for that OAuth client.

## AI and Optional Services

The web app can start without provider credentials, but caption generation and AI helper calls require valid provider configuration in the backend `.env`. The project uses `NVIDIA_API_KEY` and `GROQ_API_KEY` for its AI integrations. Google OAuth, email delivery, and Razorpay billing also require their respective credentials; they are not needed just to start the local servers.

For local email testing, the console email backend prints messages in the Django terminal. For production, configure a real email backend and use secure, unique credentials. Never commit `.env` files or API keys.

## Useful URLs

- Frontend: <http://127.0.0.1:5173>
- Backend: <http://127.0.0.1:8000>
- Django admin: <http://127.0.0.1:8000/admin/>
- API documentation: [API.md](API.md)

## Troubleshooting

- **`can't open file 'manage.py'`:** Change directory to the inner repository folder, the one containing `manage.py`, before running Django commands.
- **`No module named 'openai'`:** Run `python -m pip install openai` in the activated virtual environment.
- **Frontend cannot reach the API:** Make sure Django is running on port 8000 and Vite is running on port 5173. Keep `VITE_API_BASE_URL` empty for the default Vite proxy configuration.
- **AI calls fail:** Check the provider API keys in the backend `.env` and read the Django terminal output for provider errors.
