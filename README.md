# Installation

## Prerequisites

- Python 3.14
- A running PostgreSQL server (default: `postgres://postgres:postgres@localhost:5432/uni_club`)

## Automatic setup (recommended)

```bash
python scripts/setup_dev.py
```

This creates `.env` from `.env.example`, sets up `.venv` and installs dependencies, creates the PostgreSQL database if it does not exist, applies migrations, and starts the development server.

Options:

```bash
python scripts/setup_dev.py --setup-only     # setup without starting the server
python scripts/setup_dev.py --skip-install   # reuse already installed packages
python scripts/setup_dev.py --no-venv        # use the current Python interpreter
```

## Manual setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS
pip install -r requirements/development.txt
cp .env.example .env            # then adjust DATABASE_URL if needed
python manage.py migrate
python manage.py runserver
```

## Environment variables

See `.env.example`:

```dotenv
DJANGO_SETTINGS_MODULE=config.settings.development
DJANGO_SECRET_KEY=insecure-dev-secret-key-change-me
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0,app
DATABASE_URL=postgres://postgres:postgres@localhost:5432/uni_club
```

For production, use `DJANGO_SETTINGS_MODULE=config.settings.production` with `requirements/base.txt` and replace `DJANGO_SECRET_KEY` with a secure value.
