# LearnStar ⭐

KS2 Maths & English practice for 8-year-olds, with tutor/admin dashboard.

## Features

- **Student accounts** — register, log in from any device, progress saved server-side
- **10 questions per topic, all on one page** — students answer a full set before submitting
- **Auto-marking and feedback** — every answer marked instantly with constructive explanation
- **Never repeats** — used question IDs tracked per student
- **Admin dashboard** — see all students, session history, topic performance, and progress charts
- **Separate admin login** at `/admin`

## Topics

**Maths:** Addition · Subtraction · Times Tables · Division · Rounding · Place Value · Fractions · Word Problems

**English:** Word Types · Homophones · Synonyms · Comprehension · Sentence Types · Apostrophes · Prefixes

## Running locally

```bash
pip install -r requirements.txt
python app.py
```

Visit http://localhost:5000 — the SQLite database is created automatically.

## Deploying to Render

1. Push this repo to GitHub
2. On Render: **New → Web Service**, connect the repo
3. Set **Build Command**: `pip install -r requirements.txt`
4. Set **Start Command**: `gunicorn app:app`
5. Add environment variables:
   - `SECRET_KEY` — a long random string
   - `ADMIN_PASSWORD` — your chosen admin password
   - `DATABASE_URL` — auto-filled if you add a Render PostgreSQL database

## Environment variables

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | Flask session secret | `learnstar-dev-change-in-prod` |
| `ADMIN_PASSWORD` | Password for `/admin` login | `learnstar-admin` |
| `DATABASE_URL` | PostgreSQL URL (Render sets this automatically) | SQLite locally |
