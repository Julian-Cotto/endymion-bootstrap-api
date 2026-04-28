# Local Runtime Modes

This document explains the local runtime modes for the shell bootstrap API.

---

## Purpose

The bootstrap API currently supports two practical local modes:

- mock mode
- registry mode

These modes affect how the API builds responses for:

- `/api/shell/bootstrap`
- `/api/runtime/features`

---

## Mode selection

Mode is controlled by:

```env
BOOTSTRAP_MODE=mock

```

or:

```env
BOOTSTRAP_MODE=registry

```

---

## Mock mode

In mock mode, the API uses local configured feature definitions.

### Typical use

- quick local development
- validating shell integration without a live registry
- validating feature entry URLs and backend base URLs

### Expected behavior

- features come from `MOCK_FEATURES_JSON`
- shell/bootstrap payload is built locally
- runtime payload is built locally

---

## Registry mode

In registry mode, the API uses the configured registry client.

### Typical use

- validating real feature discovery
- validating permission and flag filtering
- preparing for production-style registry-backed loading

### Expected behavior

- features come from registry client responses
- registry feature payloads are validated
- bootstrap and runtime payloads are built from validated registry manifests

---

## Important local URLs

### Bootstrap endpoint

```
http://localhost:8001/api/shell/bootstrap

```

### Runtime endpoint

```
http://localhost:8001/api/runtime/features

```

---

## Current local feature ports

### Orders

- backend: `8100`
- bootstrap mock: `3050`
- frontend: `3200`

### Catalog

- backend: `8200`
- bootstrap mock: `3060`
- frontend: `3300`

---

## Typical local shell settings

In the shell repo:

```env
VITE_RUNTIME_SOURCE_MODE=registry
VITE_REGISTRY_RUNTIME_URL=http://localhost:8001/api/runtime/features
VITE_BOOTSTRAP_URL=http://localhost:8001/api/shell/bootstrap

```

This lets the shell consume the runtime endpoint while the bootstrap API can run in mock or registry mode.

---

## Suggested local sequence

1. Start orders feature
2. Start catalog feature
3. Start bootstrap API
4. Start shell
5. Verify `/api/runtime/features`
6. Verify shell loads both features

