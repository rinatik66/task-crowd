# task-crowd

A Flask marketplace MVP for task posting, assignment, moderation, and basic payout flows.

This public-safe version shows the product structure behind a small crowdsourcing platform: customers create tasks, workers claim and submit them, and admins review outcomes.

## Core flows

- email registration and login
- role-based access for customer, worker, and admin
- task creation with category, price, and deadline
- worker task pickup and submission
- moderation queue for submitted work
- basic balance, deposit, withdrawal, and transaction views

## Stack

- Flask
- SQLAlchemy
- Flask-Login
- Flask-Migrate
- Jinja templates
- PostgreSQL or SQLite

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python init_db.py
python app.py
```

Then open `http://127.0.0.1:5000`.

## Configuration

Environment variables are read from `.env`:

- `SECRET_KEY`
- `JWT_SECRET_KEY`
- `DATABASE_URL`

A starter config is provided in `.env.example`.

## Demo accounts

`init_db.py` creates three demo users:

- `admin@example.com`
- `customer@example.com`
- `worker@example.com`

Default password: `changeme123`

## Notes

- This repository is an MVP snapshot prepared for public sharing.
- Local virtual environments, private config, and generated artifacts were removed.
- The public version prioritizes the core marketplace workflow over production hardening.
