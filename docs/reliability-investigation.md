# Search reliability investigation

## Evidence

The existing Kubernetes logs show intermittent `502` responses from `/api/weather`, interspersed with successful `200` responses for the same cities. Favorites continue to return `200`. This is an upstream lookup failure, not evidence of a Vue process crashing. Direct probes from the deployed backend reached geocoding and forecast endpoints successfully during investigation; the historical transport/status cause cannot be recovered because the previous code discarded those details.

## Changes

- Retry a transient transport failure or provider 429/500/502/503/504 once, with a short backoff and bounded HTTP timeouts.
- Cache successful provider responses for 60 seconds per process. During an outage, reuse a response younger than 15 minutes and explicitly mark it stale. Cache is bounded to 256 keys and is lost on restart. No cross-Pod cache or guarantee of first-search availability is claimed.
- Log provider stage, exception class, attempt and status without response bodies or credentials.
- Convert invalid JSON and incomplete weather payloads into controlled errors.
- Treat search-history recording as best effort after successful weather retrieval; roll back failed writes and expose `history_recorded: false` rather than discarding a usable forecast. Favorites still require the database.
- Abort superseded frontend requests, enforce a 30-second client deadline, preserve the last successful weather card, and explain invalid responses/timeouts.

## Limitations

Retries cannot repair an internet outage or provider downtime. The original intermittent failure's exact cause remains unproven; new logs make recurrence diagnosable. A broken port-forward also interrupts access independently of application code. Readiness `/health` remains process-only. No changes were applied to the live Kubernetes deployment during this branch's development.
