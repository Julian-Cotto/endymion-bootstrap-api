from __future__ import annotations

import httpx


class RegistryClient:
    def __init__(
        self,
        base_url: str | object,
        read_token: str | None = None,
        timeout_seconds: float = 10.0,
    ):
        if not isinstance(base_url, str):
            base_url = getattr(base_url, "registry_base_url", "http://localhost:8010")

        self.base_url = base_url.rstrip("/")
        self.read_token = read_token
        self.timeout_seconds = timeout_seconds

    async def get_active_features(self, environment: str) -> list[dict]:
        url = f"{self.base_url}/api/runtime/features"

        headers = {"Accept": "application/json"}

        if self.read_token:
            headers["Authorization"] = f"Bearer {self.read_token}"

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(
                url,
                params={"environment": environment},
                headers=headers,
            )

        response.raise_for_status()

        return self._extract_feature_list(response.json())

    # ✅ RESTORED — tests depend on this
    def _extract_feature_list(self, payload) -> list[dict]:
        if isinstance(payload, list):
            return payload

        if isinstance(payload, dict):
            features = payload.get("features")
            if isinstance(features, list):
                return features

        raise ValueError("Invalid registry response shape.")