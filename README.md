# Car Sales

A Django REST Framework and React monorepo for a modern car dealership platform.
The legacy Django application is retained at the repository root for reference;
new implementation work lives in `backend/` and `frontend/`.

## Architecture

```text
React/Vite SPA -> Django REST API -> PostgreSQL
                                  -> Redis + Celery
```

## Local setup with Docker

```powershell
Copy-Item backend/.env.example backend/.env
docker compose up --build
```

Services:
- API: <http://localhost:8000/api/v1/>
- API docs: <http://localhost:8000/api/docs/>
- Health: <http://localhost:8000/api/v1/health>
- Frontend: <http://localhost:5173/>

## Local setup without Docker

Requirements: Python 3.12, Node.js 20+, PostgreSQL 16, Redis 7.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements/dev.txt
Copy-Item backend/.env.example backend/.env
python backend/manage.py migrate
python backend/manage.py runserver
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

## Environment

Backend secrets and infrastructure settings are defined in
`backend/.env.example`. Copy it to `backend/.env` for local development. Never
commit `.env` or real credentials.

## Tests

```powershell
python -m pytest -c backend/pytest.ini backend
python backend/manage.py check --settings=config.settings.prod
cd frontend
npm test
npm run build
```

## API documentation

- Swagger UI: `/api/docs/`
- OpenAPI schema: `/api/schema/`

## Deployment

Use `docker-compose.prod.yml` in a later implementation phase. Production
must set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`,
`REDIS_URL`, secure cookies, HTTPS, and a strict CORS allow-list.
