# Architecture

- `apps/web` - UI assets (server-rendered templates in `app/` and `components/`, `lib/` scripts, `public/` static files). Replaceable by a SPA (e.g. Next.js) that talks to the API.
- `services/api` - FastAPI backend: `api/` routes, `core/` config/db/security, `models/` schema, `schemas/` AI output validation, `services/` business logic (ingest, AI, review, report), `workers/` background jobs.
- `packages/shared` - constants shared across clients (document types, severities).
- `infra/` - Docker build and compose.

Citation flow: upload -> segments (document, page, clause) -> AI cites segment ids + verbatim quotes -> server verifies quotes -> UI/report link to `/documents/{id}/view?seg={segment_id}`.
