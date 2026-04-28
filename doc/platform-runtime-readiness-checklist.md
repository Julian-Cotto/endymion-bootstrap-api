# Platform Runtime Readiness Checklist

## Current Working Runtime Flow

```text
Shell
  -> shell-bootstrap-api
  -> app-platform-registry-service
  -> active feature manifests
  -> shell-bootstrap-api visibility filtering
  -> shell renders enabled features
```

## Verified Local Services

| Service | Port | Purpose |
|---|---:|---|
| Shell | 3000 | Hosts UI and loads features |
| shell-bootstrap-api | 8001 | Runtime/bootstrap API |
| app-platform-registry-service | 8010 | Feature registry |
| Orders frontend | 3200 | Orders microfrontend |
| Orders backend | 8100 | Orders API |
| Catalog frontend | 3300 | Catalog microfrontend |
| Catalog backend | 8200 | Catalog API |

## Local Startup Order

1. Start feature services.
2. Start `app-platform-registry-service`.
3. Verify registry:

```bash
curl -s "http://localhost:8010/api/runtime/features?environment=local" | jq
```

4. Start `shell-bootstrap-api`.
5. Verify runtime features:

```bash
curl -s http://localhost:8001/api/runtime/features \
  -H "Authorization: Bearer <local-jwt>" | jq
```

6. Start shell.
7. Verify browser renders Orders and Catalog.

## Required Local Env Vars

### shell-bootstrap-api

```env
BOOTSTRAP_MODE=registry
REGISTRY_BASE_URL=http://localhost:8010
APP_ENV=local
AUTH_ISSUER=https://issuer.example.com
AUTH_AUDIENCE=api://shell-bootstrap
AUTH_ALLOWED_ALGS_CSV=HS256
AUTH_JWKS_URL=
```

### app-platform-shell/shell

```env
VITE_RUNTIME_SOURCE_MODE=registry
VITE_REGISTRY_RUNTIME_URL=http://localhost:8001/api/runtime/features
VITE_BOOTSTRAP_URL=http://localhost:8001/api/runtime/features
VITE_MOCK_ACCESS_TOKEN=<local-jwt>
```

## Dev-Only Shortcuts

These are acceptable locally only:

- HS256 local JWT
- empty `AUTH_JWKS_URL`
- `NoopFlagService` enabling all flags
- local mock access token in shell `.env.local`

## Must Change Before Production

- Use Entra-issued access tokens.
- Set `AUTH_ALLOWED_ALGS_CSV=RS256`.
- Set `AUTH_JWKS_URL` to Entra JWKS discovery endpoint.
- Replace local mock shell token handling.
- Replace `NoopFlagService` with Azure App Configuration.
- Store secrets in Key Vault / managed deployment settings.
- Add structured audit logging.
- Add deployment pipeline validation for registry publish/activation.

## Smoke Tests

```bash
pytest -q
```

```bash
curl -s http://localhost:8001/api/runtime/features \
  -H "Authorization: Bearer <local-jwt>" | jq
```

Expected:

```json
{
  "environment": "local",
  "permissions": [
    "orders.view",
    "catalog.view"
  ],
  "features": [
    {
      "featureKey": "catalog"
    },
    {
      "featureKey": "orders"
    }
  ]
}
```

## Current Definition of Done

- Registry returns active local feature manifests.
- Bootstrap API consumes registry runtime endpoint.
- JWT is accepted and mapped to permissions.
- Flags allow local feature visibility.
- Shell renders registry-driven Orders and Catalog.
- Full test suite is green.