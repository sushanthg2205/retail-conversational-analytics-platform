
import json

import httpx
import pytest

from src.mcp_server.cube_client import CubeClient


class FakeResponse:
    def __init__(self, payload=None, status_code=200, json_error=None):
        self.payload = payload
        self.status_code = status_code
        self.json_error = json_error

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request("GET", "http://localhost/load")
            response = httpx.Response(
                self.status_code,
                request=request,
            )
            raise httpx.HTTPStatusError(
                "HTTP error",
                request=request,
                response=response,
            )

    def json(self):
        if self.json_error:
            raise self.json_error

        return self.payload


def test_successful_cube_query(monkeypatch):
    expected = [{"orders": "50000"}]

    def fake_get(*args, **kwargs):
        return FakeResponse({"data": expected})

    monkeypatch.setattr(httpx, "get", fake_get)

    client = CubeClient()

    assert client.load({"measures": ["orders.total"]}) == expected


def test_empty_cube_data(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse({"data": []}),
    )

    assert CubeClient().load({}) == []


def test_connection_failure(monkeypatch):
    def fake_get(*args, **kwargs):
        raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(httpx, "get", fake_get)

    with pytest.raises(RuntimeError, match="Cube API request failed"):
        CubeClient().load({})


def test_timeout_failure(monkeypatch):
    def fake_get(*args, **kwargs):
        raise httpx.TimeoutException("Request timed out")

    monkeypatch.setattr(httpx, "get", fake_get)

    with pytest.raises(RuntimeError, match="Cube API request failed"):
        CubeClient().load({})


def test_http_error(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(status_code=500),
    )

    with pytest.raises(RuntimeError, match="Cube API request failed"):
        CubeClient().load({})


def test_invalid_json_response(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(
            json_error=json.JSONDecodeError("Invalid JSON", "x", 0)
        ),
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        CubeClient().load({})


def test_non_object_response(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(["unexpected"]),
    )

    with pytest.raises(RuntimeError, match="must be a JSON object"):
        CubeClient().load({})


def test_cube_query_error_payload(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"error": "Unknown measure"}
        ),
    )

    with pytest.raises(RuntimeError, match="Unknown measure"):
        CubeClient().load({})


def test_missing_data_field(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse({"message": "success"}),
    )

    with pytest.raises(RuntimeError, match="missing the 'data' field"):
        CubeClient().load({})


def test_data_must_be_list(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"data": {"orders": 100}}
        ),
    )

    with pytest.raises(RuntimeError, match="must be a list"):
        CubeClient().load({})


def test_data_rows_must_be_objects(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"data": ["unexpected row"]}
        ),
    )

    with pytest.raises(RuntimeError, match="rows must be JSON objects"):
        CubeClient().load({})


def test_query_must_be_dictionary():
    with pytest.raises(ValueError, match="dictionary"):
        CubeClient().load("invalid")


def test_authorization_header(monkeypatch):
    captured = {}

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse({"data": []})

    monkeypatch.setattr(httpx, "get", fake_get)
    monkeypatch.setenv("CUBE_API_TOKEN", "test-token")

    client = CubeClient()
    client.load({"measures": ["orders.total"]})

    assert captured["headers"]["Authorization"] == "test-token"


def test_query_is_serialized(monkeypatch):
    query = {"measures": ["orders.total"]}
    captured = {}

    def fake_get(url, **kwargs):
        captured.update(kwargs)
        return FakeResponse({"data": []})

    monkeypatch.setattr(httpx, "get", fake_get)

    CubeClient().load(query)

    assert json.loads(captured["params"]["query"]) == query
