# Weather Ops Dashboard

A local portfolio project for learning application delivery, Kubernetes, observability, and image vulnerability triage. Deployment to Docker Desktop Kubernetes is explicit; GitHub Actions handles checks, scanning, and image publishing.

A Vue weather dashboard backed by FastAPI, Open-Meteo and PostgreSQL. The project demonstrates building images with GitHub Actions, deploying to local Kubernetes, preserving database data, and observing HTTP traffic with Prometheus and Grafana.

## What works today

- Current conditions, 24-hour forecasts, selectable seven-day outlook, and city-local clock.
- Shared favorite creation, selection, deletion, and animated navigation.
- Studio (light) and Observatory (dark), with a remembered Auto/Light/Dark preference. Auto uses the computer’s current time and the displayed city’s solar schedule: dark thirty minutes before sunset, light at sunrise. System theme is the fallback when solar data is unavailable.
- Clothing, umbrella, and sun-protection suggestions using temperature, rain probability, and UV thresholds.
- Search-history recording after successful lookups; no history UI or accounts.
- Docker Compose for a complete local stack.
- Kubernetes Deployments, internal Services, a database PVC, Secrets, ConfigMap and HTTP readiness probes.
- CI linting, formatting, tests, fresh-database migration verification and image builds.
- GHCR publishing with ARM64/AMD64 variants, commit tags and a mutable latest tag.
- Trivy compares each architecture with its published baseline, blocks new/worsened or fixable HIGH/CRITICAL findings, and publishes the exact scanned image artifacts. Manual main-branch overrides require a recorded reason.
- Helm-installed kube-prometheus-stack 96.2.1, backend request metrics, ServiceMonitor and a provisioned three-panel dashboard.

## Screenshots

The same dashboard in its two themes, captured from the local demo:

### Studio / light

![Studio theme showing a city forecast and favorite cities](docs/screenshots/studio.jpg)

### Observatory / dark

![Observatory theme showing the hourly forecast and weather guidance](docs/screenshots/observatory.jpg)

The header’s theme icon cycles Light → Dark → Automatic. It fades between a sun, moon, and combined symbol; hover or keyboard focus reveals the current setting underneath. Repository, email, and LinkedIn links sit alongside it. Forecasts are fetched at search time; the city clock updates every second. Favorites are shared across demo users, not private accounts.

### Short demos

- [Watch favorite-city switching](docs/demos/city-switching.mp4)
- [Watch Light / Dark / Automatic transitions](docs/demos/theme-modes.mp4)

These are silent recordings of the local application. Theme changes in the clip are triggered manually through the icon; Auto follows the selected city’s sunrise and sunset.

![Seoul seven-day forecast](docs/screenshots/weekly-seoul.jpg)

## Runtime architecture

```mermaid
flowchart LR
  Browser -->|localhost:8080 port-forward| Frontend[frontend-service:80 / Nginx]
  Frontend -->|/api/| Backend[backend-service:8000 / FastAPI]
  Backend -->|weather and geocoding| Provider[Open-Meteo]
  Backend -->|favorites and search history| DB[db-service:5432 / PostgreSQL]
  DB --> PVC[postgres-data PVC]
  Prometheus -->|ServiceMonitor /metrics| Backend
  Grafana -->|PromQL| Prometheus
```

The browser uses one origin. Database credentials never belong in VITE variables. The frontend is static after build; changing nginx.conf requires a new frontend image. Kubernetes Service names and Nginx upstreams must agree. Compose provides backend-service as a network alias.

## Delivery architecture

```mermaid
flowchart LR
  Push --> Checks[Python lint + tests + migrations / Vue lint + build / container builds]
  Checks --> Scan[Trivy candidate vs published baseline / both architectures]
  Scan -->|policy passes or recorded manual override| Publish[Reusable publish.yaml / exact scanned artifacts]
  Publish --> GHCR[Frontend + backend images / commit and latest tags]
  GHCR -->|explicit apply or restart| Local[Docker Desktop Kubernetes]
```

There is no automatic deployment from GitHub-hosted runners to the laptop. Only main publishes; branch checks build and scan without promoting images. Publishing an image does not replace an existing Pod. Latest with Always checks the registry on container startup; rollout restart is explicit.

## Quick start with Compose

Requires Docker Desktop and Docker Compose. From the repository root, copy `.env.db.example` to `.env.db` only if it does not already exist. Set private credentials locally. Never commit that file.

```sh
docker compose config --quiet
docker compose build --pull
docker compose up -d db
docker compose run --rm backend python -m alembic upgrade head
docker compose up -d
docker compose ps
```

Dashboard: http://localhost:8080. Backend health: http://localhost:8001/health. API docs: http://localhost:8001/docs. Use `docker compose stop` to stop without deleting data. **Do not use `docker compose down -v`.**

## Kubernetes and monitoring

See [operations-draft.md](docs/operations-draft.md) for ordered setup, Secret handling, migrations, dashboard provisioning and troubleshooting.

## Checks

```sh
python -m ruff check backend
python -m ruff format --check backend
python -m alembic upgrade head
python -m alembic check
RUN_DB_TESTS=1 python -m pytest backend/tests -q
npm ci
npm run lint
npm test
npm run format:check
npm run build
```

Use a disposable migrated PostgreSQL instance for integration tests. Endpoint commits are isolated with transaction/savepoint fixtures. Sequence values may advance. Mocked provider tests don't demonstrate internet availability. CI verifies migrations against an empty database.

## API and observability

- GET /health: process response, not database/provider readiness.
- GET /metrics: Prometheus format, accessible through the backend Service.
- GET /api/weather?city=Ashdod: geocoding, current conditions, hourly and daily forecasts.
- GET /api/weather?city=Ashdod&location_id=1: stored-coordinate lookup.
- GET/POST /api/locations and DELETE /api/locations/{id}: shared favorites.

The metrics library excludes health and metrics probes. `http_requests_total` is a process-lifetime counter. `increase(...[5m])` estimates recent traffic and accounts for resets. Request duration sum divided by count gives average backend time, not browser rendering time. Zero server errors alone does not prove the service is healthy; check `up` too.

## Known limitations

- Local demo, no public hosting, accounts, TLS termination or abuse controls.
- An intermittent provider lookup failure produced 502 responses. Retries, explicit stale fallback and diagnostics improve resilience; the historical root cause is not proven.
- Shared favorites and history are persisted; Prometheus/Grafana storage is not configured as durable.
- Pod replacement persistence has been demonstrated; full cluster deletion durability and backup restoration have not.
- Versioned image tags are preferable for reproducible releases. Latest is retained for the requested local workflow.
- Security scans are point-in-time evidence, not a guarantee of safety. See [the initial security triage](docs/security-triage.md) and [the current image gate](docs/security-gate.md) for findings and residual risk.

## Search reliability and security

Provider calls retry transient failures once. Successful responses are cached for sixty seconds per backend process. During provider failure, cached responses under fifteen minutes old can be returned with an explicit stale notice. A failed history write rolls back without discarding an otherwise usable forecast. The frontend cancels superseded searches and preserves the previous forecast on failure. These improvements do not prove the original intermittent 502 cause or guarantee internet availability.

The security gate compares both images using the same Trivy database for each pair. Existing unfixed HIGH/CRITICAL findings remain visible. A lower total alone is not proof of safety. Scan errors and missing baselines block publication and cannot be bypassed by the vulnerability override. A Git push cannot be blocked by Actions; required checks must be configured in repository branch protection to prevent merging failed changes. See [security-gate.md](docs/security-gate.md).

Grafana and Kubernetes screenshots can be added after the final combined release is deployed; the images above document the local application preview. Never include credentials or environment files in captures.
