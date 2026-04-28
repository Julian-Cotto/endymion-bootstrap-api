# Shell Bootstrap API (BFF) Engineering & Development Guide

## 1. Purpose

The Shell Bootstrap API is a thin FastAPI backend that serves a single startup payload to the shell. It aggregates:

- active feature manifests from the Registry service
- top-level feature flags from Azure App Configuration
- authenticated user identity and permissions from Microsoft Entra ID

It returns a frontend-safe payload so the shell can build navigation, route to visible features, and pass an initial context into loaded micro frontends.

This service does **not** replace:
- the Registry service as source of truth for active feature manifests
- Azure App Configuration as source of truth for feature flag values
- feature backends as the enforcement point for business authorization and behavior flags

## 2. Responsibilities

### This service owns
- startup aggregation for the shell
- shell-visible feature filtering
- permission + availability-flag evaluation
- response shaping for the frontend
- short-lived caching of registry payloads and resolved flags

### Registry owns
- active feature manifests
- version and activation state
- route, frontend entry URL, backend base URL
- required permissions and required flags

### Azure App Configuration owns
- feature flag values
- environment labels
- rollout targeting and flag state changes

### Feature services own
- behavior-flag enforcement
- business authorization
- feature-specific bootstrap endpoints if needed

## 3. High-Level Architecture

```text
Browser Shell
    |
    | GET /api/shell/bootstrap
    v
Shell Bootstrap API (FastAPI)
    |                |                  |
    |                |                  |
    v                v                  v
Registry API   Azure App Configuration   Entra-issued user token
```

### Visibility rule

A feature is visible only if:
1. it is active in the Registry
2. the user has all `requiredPermissions`
3. all `requiredFlags` are enabled

## 4. Runtime Flow

1. The user signs in through Microsoft Entra ID.
2. The shell calls `GET /api/shell/bootstrap`.
3. The Bootstrap API validates the incoming user token.
4. The Bootstrap API fetches active features from the Registry runtime endpoint.
5. The Bootstrap API resolves top-level flags from Azure App Configuration.
6. The Bootstrap API extracts effective permissions from the validated token.
7. The Bootstrap API filters visible features.
8. The Bootstrap API returns a single startup payload to the shell.

## 5. API Design

### `GET /api/shell/bootstrap`

Returns the startup payload for the current authenticated user.

#### Sample response

```json
{
  "environment": "test",
  "user": {
    "id": "user-123",
    "displayName": "Boris Moshkovich",
    "email": "user@example.com"
  },
  "permissions": ["orders.view", "inventory.view"],
  "flags": {
    "orders.enabled": true,
    "orders.ui.new-search": false,
    "inventory.enabled": true
  },
  "features": [
    {
      "featureKey": "orders",
      "displayName": "Orders",
      "route": "/orders",
      "version": "1.4.2",
      "nav": {
        "label": "Orders",
        "icon": "shopping-cart",
        "group": "Operations",
        "order": 30
      },
      "frontend": {
        "entryUrl": "https://portal-cdn.company.com/orders/1.4.2/entry.js"
      },
      "backend": {
        "apiBaseUrl": "https://orders-api-test.company.com"
      }
    }
  ],
  "metadata": {
    "generatedAtUtc": "2026-03-23T16:00:00Z",
    "degraded": false,
    "cacheBackend": "memory"
  }
}
```

### `GET /health`

Returns a basic health check.

### `GET /health/dependencies`

Returns dependency health for Registry and App Configuration. Keep this internal.

## 6. Repository Layout

```text
shell-bootstrap-api/
├── app/
│   ├── api/
│   │   └── routes_bootstrap.py
│   ├── core/
│   │   ├── auth.py
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   └── logging.py
│   ├── schemas/
│   │   ├── bootstrap.py
│   │   ├── registry.py
│   │   └── user.py
│   ├── services/
│   │   ├── appconfig_service.py
│   │   ├── bootstrap_service.py
│   │   ├── cache.py
│   │   ├── permissions.py
│   │   └── registry_client.py
│   └── main.py
├── infra/
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   ├── versions.tf
│   └── terraform.tfvars.example
├── tests/
│   ├── test_bootstrap_service.py
│   └── test_visibility.py
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── cd.yml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
└── .env.example
```

## 7. Configuration

The service is configured entirely through environment variables.

| Variable | Purpose |
|---|---|
| `APP_ENV` | Environment name such as dev, test, prod |
| `APP_CONFIGURATION_ENDPOINT` | Azure App Configuration endpoint |
| `APP_CONFIGURATION_LABEL` | Label used to resolve environment-specific flags |
| `REGISTRY_URL` | Base URL for the Registry runtime API |
| `REGISTRY_AUDIENCE` | Entra audience/scope for Registry runtime API |
| `ENTRA_TENANT_ID` | Entra tenant ID |
| `ENTRA_AUDIENCE` | Expected audience for this API |
| `ENTRA_ISSUER` | Token issuer, usually `https://login.microsoftonline.com/<tenant-id>/v2.0` |
| `CACHE_BACKEND` | `memory` or `redis` |
| `CACHE_TTL_SECONDS` | Default cache TTL |
| `REDIS_URL` | Redis connection string when using Redis |
| `BOOTSTRAP_INCLUDE_FLAG_PREFIXES` | Comma-separated prefixes the shell may receive, such as `shell.,orders.` |
| `CORS_ALLOW_ORIGINS` | Comma-separated allowed origins |

## 8. Authentication and Permissions

The service validates user JWTs issued by Microsoft Entra ID using the tenant JWKS endpoint.

### Token expectations
- issuer must match `ENTRA_ISSUER`
- audience must match `ENTRA_AUDIENCE`
- signature must validate
- token must not be expired

### Permissions
Permissions come from:
- `roles` claim by default
- optionally `scp` claim for delegated scopes
- optionally `groups` claim if you choose to map groups elsewhere

For shell filtering, the default behavior is:
- `roles` become effective permissions

Example permissions:
- `orders.view`
- `inventory.view`

## 9. Azure App Configuration Strategy

### Top-level availability flags
The shell consumes:
- `orders.enabled`
- `inventory.enabled`
- `billing.enabled`

### Optional frontend UX flags
The shell may also receive a small allowlisted subset such as:
- `orders.ui.new-search`
- `shell.compact-navigation`

### What the shell should not get
- every feature flag in the system
- API-only flags
- jobs/listeners flags that are irrelevant to the browser

## 10. Caching Strategy

### Default
Use in-memory cache first.

### Optional upgrade
Use Redis later by setting `CACHE_BACKEND=redis`.

### Recommended early TTLs
- registry response: 30 seconds
- resolved flags: 30 seconds
- full bootstrap payload: 15 seconds

### Redis key examples
- `registry:test`
- `flags:test:orders.enabled,inventory.enabled`
- `bootstrap:test:user-123:orders.view|inventory.view`

## 11. Infrastructure Boundary

This repository provisions **only service-specific infrastructure**.

### This repository should create
- the Bootstrap Container App
- role assignment to read Azure App Configuration
- optional role assignment to pull from shared ACR

### This repository should not create
- ACR
- PostgreSQL server
- Azure App Configuration store
- Container Apps Environment
- Log Analytics workspace
- shared networking
- shared DNS

Those belong in the shared platform infrastructure repository.

## 12. CI/CD Model

### CI
- install dependencies
- lint and run tests
- build container image

### CD
- authenticate to Azure via OIDC
- push image to shared ACR
- deploy Bootstrap service using Terraform
- update Container App revision

This pipeline does not control feature rollout. Rollout remains:
- Registry activation for features
- Azure App Configuration flag changes for availability and behavior

## 13. Local Development

### Prerequisites
- Python 3.12
- Redis optional
- Azure login if testing live App Configuration
- mocked Registry if preferred

### Start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

## 14. Production Recommendations

Start with:
- memory cache
- one bootstrap endpoint
- short TTLs
- direct Registry runtime client
- Azure App Configuration via managed identity

Add later if needed:
- Redis
- distributed tracing
- richer diagnostics
- feature-specific bootstrap sub-endpoints
- user/group-aware flag targeting in the shell payload

## 15. Functional Notes

This scaffold is fully runnable and functionally complete, but it is still **configuration-driven**:
- Entra tenant, audience, and issuer must be set
- Azure App Configuration endpoint must exist
- Registry runtime API must be reachable
- shared Container Apps environment and ACR must already exist

That is expected and correct for this service because those shared artifacts belong in the platform foundation repository.
