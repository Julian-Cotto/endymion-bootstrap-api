# Auth and Permissions

## Runtime flow

```text
Shell
  -> Authorization: Bearer <token>
  -> Bootstrap API
  -> JWT validation
  -> claims to roles
  -> roles to permissions
  -> feature visibility filtering
  -> runtime/bootstrap response
```

## Registry mode

In registry mode, `/api/runtime/features` and `/api/shell/bootstrap` require a bearer token.

Without a token, the API returns:

```text
401 Missing bearer token.
```

## Mock mode

Mock mode is local-development only.

In mock mode:

- debug headers are allowed
- default local user may be used
- permissions may be broad for local testing

## Claims to roles

Supported claim sources:

- `roles`
- `groups`
- `scp`
- `wids`

Configured through:

```env
AUTH_ROLES_CLAIM=roles
AUTH_GROUPS_CLAIM=groups
AUTH_SCOPE_CLAIM=scp
AUTH_WIDS_CLAIM=wids
```

## Roles to permissions

Configured through:

```env
ROLE_PERMISSION_MAP_JSON={"developer":["orders.view","catalog.view"],"orders.view":["orders.view"],"catalog.view":["catalog.view"],"admin":["*"]}
```

## Permission rules

- `admin` maps to wildcard access.
- Regular roles map only to explicit permissions.
- Unknown roles grant no permissions.
- Empty permission set means no feature access.

## Feature visibility

A feature is visible only when:

1. all required permissions are present
2. all required flags are enabled

## Cache keys

Bootstrap/runtime cache keys are versioned:

```text
bootstrap:v2:<environment>:<user-id>:<permissions>
runtime:v2:<environment>:<user-id>:<permissions>
```