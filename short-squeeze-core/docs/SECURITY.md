# Security

## Credential boundary

Credentials are runtime configuration, not source. `.env`, `.private`, tokens,
cookies, authenticated URLs, and provider caches are prohibited from the handoff
release. `.env.example` contains placeholders only. The repository gitignores
`.env` and `.env.*` while keeping `.env.example` tracked.

## Runtime boundary

| Mode | Private file | Local IBKR probe | Bind |
|---|---|---|---|
| `FROZEN_DEMO` | Not loaded | No | Loopback |
| `CLOUD_PROVIDER_MODE` | Not loaded | No local probe | `0.0.0.0:$PORT` |
| `LOCAL_FULL` | Allowed | Optional | Loopback |

The application exposes no account, position, order, execution, or trading
capability.

## Output boundary

Public API errors and release tools omit secret values, private absolute paths,
tracebacks, and personal identifiers. The release audit reports category, relative
path, line number, and counts while withholding matched content.

## API hardening

Cloud provider mode enforces CSRF by default. Set `CSRF_PROTECTION=0` only for
a deliberate opt-out; local mode defaults off. `LOCK_SENSITIVE_API` remains
opt-in. Set flags via process environment or platform secrets (see
`.env.example`).

| Variable | Default | Effect |
|---|---|---|
| `CSRF_PROTECTION` | cloud: on; local: off | State-changing requests require `X-CSRF-Token` matching the `squeeze_csrf` cookie from `GET /api/csrf-token` |
| `LOCK_SENSITIVE_API` | off | When `1`/`true`, cloud mode rejects unauthenticated `/api/export`, `/api/logs/*`, and `/api/collectors/*` unless a valid CSRF cookie/header pair is present. `LOCAL_FULL` remains open |

If a CSRF cookie is already present, mutating requests validate it even when
`CSRF_PROTECTION` is off (soft-gate for local UI adoption without redeploy secrets).

Clients must fetch the token pair before mutating in cloud mode. Recipe:
[how-to-guides.md](how-to-guides.md#enable-optional-security-locks).

## Public demo profile (read-only)

Use `SQUEEZE_PUBLIC_DEMO=1` for a credential-free public demonstration. It
requires `FROZEN_DEMO` and fails closed in any provider-capable mode.

```bash
SQUEEZE_APP_MODE=FROZEN_DEMO \
GUIDED_DEMO=1 \
SQUEEZE_PUBLIC_DEMO=1 \
HOST=0.0.0.0 \
PORT=8080 \
python -m apps.research_screener --no-browser
```

The profile rejects every POST/PUT/PATCH/DELETE request, blocks
`/api/export`, `/api/logs/*`, `/api/collectors/*`, and `/api/phase-3d/*`,
ignores `refresh=true` on read routes, skips live bootstrap and collectors, and
applies a stricter 120-request-per-minute, per-IP cap. Do not set provider
credentials on the demo service; the mode check prevents them from being used.

The server sends a same-origin Content-Security-Policy (scripts are restricted;
inline style attributes remain allowed for the existing UI), `Referrer-Policy`,
`Permissions-Policy`, and HSTS when the request arrives over HTTPS. The public
demo should still be placed behind a platform TLS terminator and, if it is
embedded in a portfolio, given a scoped `frame-ancestors` policy rather than
removing the default frame protection.

## Deploy mirror integrity

Before Railway upload, run `python tools/check_railway_mirror.py` (or
`make check-railway-mirror`) so `.railway-deploy/` matches `apps/`, `src/`,
`scripts/`, `tools/`, and `pyproject.toml`. The check does not modify files.

## Operator responsibilities

- Store credentials in the deployment platform's secret manager.
- Use a unique read-only IBKR client identifier.
- Apply provider rate limits and entitlements.
- Run the release audit and an independent secret scanner before distribution.
- Rotate any credential found in tracked content; the application does not rotate
  credentials automatically.
- Do not commit `.env` or `.private/providers.env`.
