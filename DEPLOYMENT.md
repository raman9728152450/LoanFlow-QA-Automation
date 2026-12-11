# LoanFlow Main Render and Neon Deployment Preparation

This document prepares, but does not perform, the public Main deployment.

## Architecture

Only the Main environment is deployed publicly:

| Environment | Frontend | API | Database |
|---|---|---|---|
| Main | Vercel static site | Render web service | Prepared Neon PostgreSQL database |
| QA/Dummy | Local React frontend | Local FastAPI backend | Existing local SQLite database |

Keep the existing ngrok and local QA setup unchanged. Do not create a second cloud frontend, backend, or database.

## Render backend settings

Create one Render web service for Main. Use:

```text
Runtime: Python
Build command: pip install -r requirements.txt
Start command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
Health check: /health
```

Set these exact environment variable names in the Render Main service:

```text
APP_ENV=production
DATABASE_URL=<Neon PostgreSQL connection URL>
JWT_SECRET_KEY=<independent strong random secret>
RATE_LIMIT_HMAC_KEY=<independent strong random key of at least 32 characters>
CORS_ALLOWED_ORIGINS=<exact HTTPS Vercel Main origin>
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

Do not use local JWT secrets, credentials, database files, or ngrok URLs.

`DATABASE_URL` may use `postgres://` or `postgresql://`. The backend normalizes both forms to SQLAlchemy's `psycopg` driver. Neon URLs should include their normal SSL parameters.

`CORS_ALLOWED_ORIGINS` accepts a comma-separated origin list or a JSON array. Production rejects wildcard origins and requires HTTPS.

## Neon database

Use the existing prepared Neon Main database only. Store its URL only in the Render Main service's `DATABASE_URL` variable.

Do not upload or copy `loan_management.db`, `loanflow_demo.db`, SQLite journals, or local customer data. The application creates SQLAlchemy tables automatically at startup.

No second cloud or QA database is created.

## Vercel frontend

Build one static Vite frontend for Main. Configure:

```text
VITE_API_BASE_URL=https://<main-render-api-host>/api/v1
```

The frontend must not contain JWT secrets or database credentials.

## Local QA compatibility

The Dummy/QA website continues to use the existing local React frontend, FastAPI backend, and SQLite database. The default `.env.example` database remains SQLite.

PostgreSQL support is additive:

- SQLAlchemy uses the `psycopg[binary]` driver for PostgreSQL URLs.
- SQLite remains the local and automated-test fallback.
- PostgreSQL and SQLite receive dialect-specific rate-limit upserts.
- Database engines use connection pre-ping and recycling for hosted deployments.
- Refresh-token and logout SQL uses SQLAlchemy constructs supported by SQLite and PostgreSQL.

## Validation status

Deployment work is intentionally not executed. The project has not been deployed, credentials have not been requested, the GitHub repository has not been changed, and local/QA services and databases are unchanged.

Live PostgreSQL verification must wait until the Render backend is deployed.
