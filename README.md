# Pinboard — a Reddit-style community forum

A community discussion platform built with Django: users create or join topic-based
communities, submit text/link/image posts, reply in nested comment threads, and upvote
or downvote content. Built as a course project demonstrating CRUD, authentication,
authorization, registration, and error handling in Django.

## Features

- **Communities** — create a community, browse/search all communities, join or leave one
- **Posts** — submit text, link, or image posts to a community; edit or delete your own
- **Nested comments** — reply to a post or to another comment, recursively, with delete
  for your own comments
- **Voting** — upvote/downvote posts and comments (AJAX, with a working fallback if
  JavaScript is disabled), karma calculated from votes received
- **Auth** — sign up, log in, log out, per-user profile pages with bio/avatar
- **Authorization** — only an author can edit/delete their own post or comment; everything
  else is enforced server-side, not just hidden in the UI
- **Sorting & pagination** — sort by new or top (score), paginated everywhere
- **Custom error pages** — 404, 403, and 500 all render in the site's own style instead of
  Django's default debug pages
- **Responsive design** — usable from a phone up to a desktop, single design system

## Tech stack

Django 6.0, SQLite for local development (Postgres-ready for deployment via
`DATABASE_URL`), server-rendered templates (no separate frontend framework),
vanilla JavaScript for the voting AJAX, Gunicorn + WhiteNoise for production serving.

## Project structure

```
forumsite/        — project settings, root URLconf, WSGI entrypoint
forum/            — core app: Community, Post, Comment, Vote models + views/templates
accounts/         — Profile model, signup/login/profile views, auto-create-profile signal
templates/        — shared base template, per-app templates, reusable includes
static/css/       — single stylesheet, design tokens at the top
```

## Running locally

1. Clone the repo and create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate    # venv\Scripts\activate on Windows
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Copy the environment template and adjust if needed (defaults work out of the box
   for local development — you don't strictly need a `.env` file locally):
   ```bash
   cp .env.example .env
   ```

4. Run migrations and create an admin account:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

5. Start the dev server:
   ```bash
   python manage.py runserver
   ```

6. Visit `http://127.0.0.1:8000/`. Visit `/admin/` to manage data directly.

## Running tests

```bash
python manage.py test
```

## Deploying to Heroku

This repo includes a `Procfile` and reads its database/secret configuration from
environment variables, so it deploys with no code changes.

1. Create the app and add Postgres:
   ```bash
   heroku create your-app-name
   heroku addons:create heroku-postgresql:mini
   ```

2. Set the required environment variables:
   ```bash
   heroku config:set DJANGO_SECRET_KEY="$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')"
   heroku config:set DJANGO_DEBUG=False
   heroku config:set DJANGO_ALLOWED_HOSTS=your-app-name.herokuapp.com
   ```
   (`DATABASE_URL` is set automatically by the Postgres add-on.)

3. Push to deploy:
   ```bash
   git push heroku main
   ```
   The `release` line in the `Procfile` runs migrations automatically on every deploy.

4. Create an admin account on the deployed app:
   ```bash
   heroku run python manage.py createsuperuser
   ```

## Deploying elsewhere (Railway, Render, a VPS, etc.)

The same environment variables apply anywhere: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`,
`DJANGO_ALLOWED_HOSTS`, and `DATABASE_URL` pointing at a Postgres instance. Run
`python manage.py collectstatic` as part of your build step — WhiteNoise serves the
resulting files directly from the app, no separate static host needed.

## Notes on design decisions

- **SQLite locally, Postgres in production** — avoids requiring a local database
  server just to run the project, while still using a production-grade database
  where it matters.
- **Server-rendered templates instead of a separate API + frontend** — keeps the
  whole stack in Django, which is what's being evaluated here; a REST API layer
  would add real value for a mobile app or SPA frontend, but isn't needed for this
  project's scope.
- **Authorization is enforced in views, not just hidden in templates** — a user who
  guesses another user's edit URL gets a real 403, not just a missing button.
