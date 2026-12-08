# Local API

All private endpoints require an authenticated session. JSON responses contain only the signed-in account's recommendation or progress context.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/recommendation` | Explainable suggestion and validation result |
| GET | `/api/progress` | Progress endpoint metadata (charts are server-rendered) |
| GET | `/api/mathematics/demo` | Run deterministic discrete math examples |
| POST | `/workouts/log` | Save a session (CSRF token required) |
| POST | `/nutrition` | Add a meal log (CSRF token required) |
| POST | `/wearable` | Save manual activity (CSRF token required) |
| POST | `/roadmap/milestone/<id>` | Toggle a roadmap step after prerequisite validation |

Registration and login use `/register` and `/login`. All forms include Flask-WTF CSRF tokens. The API is intended for local demonstration and is not a public production API contract.
