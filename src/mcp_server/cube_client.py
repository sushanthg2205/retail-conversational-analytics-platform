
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
        if not isinstance(query, dict):
            raise ValueError("Cube query must be a dictionary.")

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

        try:
            payload = response.json()
        except ValueError as exc:
            raise RuntimeError(
                "Cube API returned invalid JSON."
            ) from exc

        if not isinstance(payload, dict):
            raise RuntimeError(
                "Cube API response must be a JSON object."
            )

        if payload.get("error"):
            raise RuntimeError(
                f"Cube query failed: {payload['error']}"
            )

        if "data" not in payload:
            raise RuntimeError(
                "Cube API response is missing the 'data' field."
            )

        rows = payload["data"]

        if not isinstance(rows, list):
            raise RuntimeError(
                "Cube API response field 'data' must be a list."
            )

        if not all(isinstance(row, dict) for row in rows):
            raise RuntimeError(
                "Cube API data rows must be JSON objects."
            )

        return rows
