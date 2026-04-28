# Entra / JWKS Authentication

## Purpose

This document describes how `shell-bootstrap-api` validates bearer tokens in production-shaped registry mode.

## Runtime flow

```text
Shell
  -> Authorization: Bearer <access token>
  -> shell-bootstrap-api
  -> JWKS key discovery
  -> JWT validation
  -> claims to roles
  -> roles to permissions
  -> visible feature list
```

## Local development mode

Local development can run without JWKS by leaving:

```env
AUTH_JWKS_URL=
AUTH_ALLOWED_ALGS_CSV=HS256
AUTH_ISSUER=https://issuer.example.com
AUTH_AUDIENCE=api://shell-bootstrap
```

In this mode, the token is decoded locally and issuer/audience are still checked.

## Production Entra mode

Production should use JWKS validation:

```env
BOOTSTRAP_MODE=registry
AUTH_ISSUER=https://login.microsoftonline.com/<tenant-id>/v2.0
AUTH_AUDIENCE=api://<api-client-id>
AUTH_ALLOWED_ALGS_CSV=RS256
AUTH_JWKS_URL=https://login.microsoftonline.com/<tenant-id>/discovery/v2.0/keys
```

## Required claims

The token must include:

```text
sub
name
email
iss
aud
```

## Role resolution

Roles are resolved from configured claims:

```env
AUTH_ROLES_CLAIM=roles
AUTH_GROUPS_CLAIM=groups
AUTH_SCOPE_CLAIM=scp
AUTH_WIDS_CLAIM=wids
```

## Permission resolution

Roles map to permissions through:

```env
ROLE_PERMISSION_MAP_JSON={"developer":["orders.view","catalog.view"],"orders.view":["orders.view"],"catalog.view":["catalog.view"],"admin":["*"]}
```

## Security rules

- Registry mode requires a bearer token.
- Production should use RS256 with JWKS.
- Local HS256 mode is for development only.
- Unknown roles grant no permissions.
- Empty permission set grants no feature access.
- Admin is the only role that should map to wildcard access.

## Verification

Start the service:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

Call runtime endpoint:

```bash
curl -s http://localhost:8001/api/runtime/features \
  -H "Authorization: Bearer <token>" | jq
```

Expected response includes:

```json
{
  "environment": "local",
  "permissions": ["orders.view", "catalog.view"],
  "features": []
}
```

Features appear only when both permissions and feature flags allow visibility.