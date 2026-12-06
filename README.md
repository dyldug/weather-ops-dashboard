# Weather Ops Dashboard

Vue 3 + Vite weather dashboard, FastAPI API, and PostgreSQL persistence.
Weather comes from Open-Meteo; no weather API key is required.

## Current stage

Saved locations: create, list, remove, and select a city for fresh weather.
Favorites are shared across visitors; there are no user accounts yet.
Saved cities use stored coordinates instead of repeating city-name geocoding.

Successful weather lookups are recorded in PostgreSQL, including repeated
searches, saved-location selections, and the automatic startup lookup.
History stores resolved names and coordinates independently of favorites,
so removing a favorite preserves its history. Failed lookups are not recorded.
There is currently no history API or UI.

History tests cover repeated successful lookups, persistence after favorite
deletion, and no history writes for unknown cities or provider failures.

## Run with Docker Compose

Requires Docker Desktop with Docker Compose. Run commands from the repository root.
Local Python and Node.js installations are not required for this workflow.

### First-time setup

Create the database configuration:

```sh
cp .env.db.example .env.db
```

Set a private database password in `.env.db`. If this file already exists,
keep it instead of overwriting it. Never commit credentials.

Build the application images, start PostgreSQL, and apply migrations:

```sh
docker compose config --quiet
docker compose build
docker compose up -d db
docker compose run --rm backend python -m alembic upgrade head
docker compose up -d
docker compose ps
```

The database should be healthy and all three services should be running.

- Dashboard: http://localhost:8080
- Backend health: http://localhost:8001/health
- API documentation: http://localhost:8001/docs

### Architecture and configuration

Nginx serves the built Vue application and forwards `/api/` requests to
`backend:8000`. FastAPI connects to PostgreSQL at `db:5432` through the
Compose network and obtains weather data from Open-Meteo.

The backend receives database credentials from `.env.db` at runtime.
Compose overrides the database host and port with `db` and `5432`.

The frontend image builds with an empty `VITE_API_BASE_URL`, so the browser
uses the same address for the frontend and API. Frontend configuration is
embedded during the image build; `.env.local` is not used by this image.

PostgreSQL data persists in the `postgres_data` named volume.
Container restarts preserve saved locations and search history.
Changing credentials in `.env.db` does not update an existing database's
users or passwords.

### Daily operation

Start the existing stack:

```sh
docker compose up -d
```

After pulling or editing application code, rebuild the images, apply any
new migrations, and recreate the application containers:

```sh
docker compose build
docker compose run --rm backend python -m alembic upgrade head
docker compose up -d
```

Inspect status and recent logs:

```sh
docker compose ps
docker compose logs --tail=50 backend frontend db
```

Stop the stack while preserving database data:

```sh
docker compose stop
```

Do not run `docker compose down -v` unless you intend to delete database data.

### Verification

Check the database revision and schema:

```sh
docker compose run --rm backend python -m alembic current
docker compose run --rm backend python -m alembic check
```

Run the backend tests inside a temporary container:

```sh
docker compose run --rm -e RUN_DB_TESTS=1 backend python -m pytest backend/tests -q
```

Integration tests roll back test writes; PostgreSQL sequences may still advance.

In the dashboard, search for a city, save it, refresh, select it, and remove it.
Save another location, restart the stack, and confirm it remains available.

The full stack and persistence after restart have been verified.
Migration checks passed against the existing database; migration from an
empty database remains to be verified.

### Troubleshooting

If the dashboard cannot load weather or favorites, check service status and
backend logs. A successful `/health` response confirms the backend responds,
but does not verify database or Open-Meteo connectivity.

If a host port is already in use, identify the process using it before
stopping anything. The stack uses ports 8080, 8001, and 5432.

The backend waits for PostgreSQL to become healthy at startup. Migrations
are an explicit setup step and do not run automatically.

## Local development without application containers

Run commands from the repository root. Requires Node.js/npm, Python, and Docker Compose.

1. Create local configuration from examples:

   ```sh
   cp .env.example .env.local
   cp .env.db.example .env.db
   ```

   Set a private local password in `.env.db`. Never commit local environment
   files or put database credentials in frontend `VITE_*` variables.
   `VITE_API_BASE_URL` is the public API address, normally `http://localhost:8000`.
   Backend database settings are `POSTGRES_USER`, `POSTGRES_PASSWORD`,
   `POSTGRES_DB`, and optional `POSTGRES_HOST`/`POSTGRES_PORT`
   (defaults: `localhost`/`5432`). Existing process variables override `.env.db`.

2. Start PostgreSQL and wait for healthy status:

   ```sh
   docker compose up -d db
   docker compose ps db
   ```

   PostgreSQL 18 stores data under `/var/lib/postgresql/18/docker` inside
   the `postgres_data` volume mounted at `/var/lib/postgresql`.
   Do not use `docker compose down -v` unless you intend to delete database data.

3. Install backend dependencies and apply migrations:

   ```sh
   python3 -m venv backend/.venv
   backend/.venv/bin/python -m pip install -r backend/requirements.txt
   backend/.venv/bin/alembic upgrade head
   backend/.venv/bin/alembic current
   backend/.venv/bin/alembic check
   backend/.venv/bin/python -m uvicorn backend.main:app --reload
   ```

4. In another terminal, start Vue:

   ```sh
   npm ci
   npm run dev
   ```

   Open http://localhost:5173. API documentation: http://localhost:8000/docs.

## Verification

```sh
backend/.venv/bin/python -m pytest backend/tests -q
RUN_DB_TESTS=1 backend/.venv/bin/python -m pytest backend/tests -q
npm run build
git diff --check
```

The first test command skips PostgreSQL integration tests. The second requires
running PostgreSQL with migrations applied. Integration tests use an outer
transaction that rolls back their writes, even when endpoints commit.
PostgreSQL sequences can still advance during testing.
Tests cover saved-location lifecycle, duplicate handling, validation, CORS,
and fetching saved weather by coordinates without contacting Open-Meteo.

Manual UI check: save a city, refresh to verify persistence, select it to load
weather, then remove it. Check that errors are visible when the API is unavailable.

## API

- `GET /health`: process liveness.
- `GET /api/weather?city=Ashdod`: city search and current weather.
- `GET /api/weather?city=Ashdod&location_id=1`: weather at stored coordinates.
- `GET /api/locations`: list shared favorites.
- `POST /api/locations`: save name, optional country, latitude, longitude.
- `DELETE /api/locations/{id}`: remove a favorite.

Migrations in `backend/migrations/versions/` version the database schema.
Review autogenerated migrations before applying them. Migrations are not backups.

## Remaining stages

Fresh-database migration verification; linting and security scans;
GitHub Actions CI; Kubernetes deployment; logs and Prometheus/Grafana;
automated delivery and portfolio documentation.
