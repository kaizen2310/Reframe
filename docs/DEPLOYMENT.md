# Deployment Guide

Reframe can be deployed as a Python web service. The repository includes a Render Blueprint
in [`render.yaml`](../render.yaml).

## Render Deployment

### Prerequisites

- A Render account
- A provider API key for at least one supported hosted provider
- A public origin for the deployed frontend, if the frontend is served separately

The default Blueprint creates a `reframe-api` web service with:

- Python 3.12
- `pip install -r requirements.txt`
- `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- `/health` health check
- Gemini as the primary provider and Groq as the fallback

During deployment, Render asks for values for variables marked `sync: false`.

## Required Environment Variables

At minimum, configure one provider:

```dotenv
PRIMARY_PROVIDER=gemini
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-4-hydrogen
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

Common hosted configuration:

```dotenv
FALLBACK_PROVIDERS=groq
GROQ_API_KEY=...
GROQ_MODEL=openai/gpt-oss-120b
GROQ_BASE_URL=https://api.groq.com/openai/v1
```

Set the deployed frontend origin explicitly:

```dotenv
ALLOWED_ORIGINS=https://reframe.example.com
```

For same-origin FastAPI hosting, use the exact public URL, without a trailing slash.

For local development, the default origins are:

```dotenv
ALLOWED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
```

## Recommended Production Settings

```dotenv
PRIMARY_PROVIDER=gemini
FALLBACK_PROVIDERS=groq,mistral
MERGE_STAGES=false
LLM_TIMEOUT_S=60
LLM_MAX_TOKENS=4096
LLM_MAX_RETRIES=5
RATE_LIMIT_PER_MIN=30
LOG_QUERIES=false
```

`MERGE_STAGES=false` is the safer default because it exposes the normal analysis gate and
prompt-building stages. Enable it only if call count is more important than provider cost
diagnostics or separate stage behavior.

## Health and Quota Checks

After deployment, verify:

```bash
curl https://reframe.example.com/health
curl https://reframe.example.com/quota
```

Expected health response shape:

```json
{
  "status": "ok",
  "prompt_version": "v8",
  "configured_providers": ["gemini", "groq"]
}
```

The quota endpoint does not expose API keys. It reports call usage, remaining configured
daily budget, reset timezone, and reset day.

## SQLite Persistence

The default `SQLITE_PATH` is `data/reframe.db`.

The SQLite file stores provider cache and quota usage. On ephemeral Render deployments,
the filesystem may be reset or unavailable between deploy/restart events. Reframe will
create a local database when the service starts, but:

- Cache entries may be lost after a restart
- Daily quota counters may reset because they depend on stored call state
- Production data may require a persistent disk or an external database

The `data/` directory is ignored by Git. Do not commit a generated database.

## Frontend and API Base URL

The frontend normally calls the same origin unless `REFRAME_API_BASE` is configured in
`app/static/config.js`.

For a separately hosted frontend, set the API base URL in the deployment's `config.js`
content and configure `ALLOWED_ORIGINS` to accept that frontend origin.

## Public Hosting Cautions

Reframe is not currently a public multi-tenant service. Before exposing it publicly:

- Add authentication or restrict access to a trusted network
- Set tight provider budgets and rate limits
- Configure an appropriate CORS allowlist
- Use HTTPS
- Keep `LOG_QUERIES=false`
- Add provider abuse monitoring
- Review provider data-use policies for the API tier
- Prevent secrets from being included in logs or error reporting
- Replace SQLite quota/caching with a persistent and concurrency-safe store if the service
  runs multiple instances

Do not expose API keys in frontend JavaScript or repository files.

## Provider Timeouts and Quota

Provider settings use:

- `LLM_TIMEOUT_S`
- `LLM_MAX_RETRIES`
- `<PROVIDER>_MIN_INTERVAL_S`
- `DAILY_BUDGET_<PROVIDER>`
- `<PROVIDER>_RESET_TZ`

Because provider limits differ by API tier and model, verify current quotas before setting
daily budgets. Reframe tracks the configured budget locally; it does not guarantee that a
provider's own live quota has the same limit.
