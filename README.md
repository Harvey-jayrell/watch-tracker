# Watch Tracker

Tracks each watch (landed cost, profit, days held) and applies the 50/40/10 profit split
(growth / personal / reserve). Whole pesos only.

## Run
    cp .env.example .env      # then edit all values
    docker compose up --build -d
    open http://localhost:8000   (health: /health)

## Test
    pip install -r requirements.txt && pytest

## Next steps (yours to build)
- Add Alembic/Flask-Migrate instead of `create_all()`
- Nightly `pg_dump` backup + restore test
- HTTPS reverse proxy (Caddy/Traefik), then COOKIE_SECURE=1
- Login rate limiting
- GitHub Actions: run tests, build image
