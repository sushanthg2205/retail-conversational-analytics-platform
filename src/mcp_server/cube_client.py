import json
import os

import httpx


class CubeClient:
    def __init__(self):
        self.base_url = os.getenv(
            "CUBE_API_URL",
            "http://127.0.0.1:4001/cubejs-api/v1",
        ).rstrip("/")

        self.token = os.getenv("CUBE_API_TOKEN", "")

    def load(self, query: dict) -> list[dict]:
        headers = {}

        if self.token:
            headers["Authorization"] = self.token

        try:
            response = httpx.get(
                f"{self.base_url}/load",
                params={"query": json.dumps(query)},
                headers=headers,
                timeout=60.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(
                f"Cube API request failed: {exc}"
            ) from exc

        payload = response.json()

        if "error" in payload:
            raise RuntimeError(
                f"Cube query failed: {payload['error']}"
            )

        return payload.get("data", [])
