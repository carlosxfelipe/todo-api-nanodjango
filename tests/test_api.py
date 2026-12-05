"""Integration tests for the Todo API routes (1:1 parity with backend/gota)."""

from __future__ import annotations

import json

import pytest
from django.test import Client
from django.test.utils import (
    setup_databases,
    setup_test_environment,
    teardown_databases,
    teardown_test_environment,
)

import app as todo_app


@pytest.fixture(scope="module", autouse=True)
def django_test_db():
    """Prepare nanodjango URLs and an isolated in-memory SQLite test database."""
    todo_app.app._prepare(is_prod=False)
    setup_test_environment()
    old_config = setup_databases(verbosity=0, interactive=False)
    try:
        yield
    finally:
        teardown_databases(old_config, verbosity=0)
        teardown_test_environment()


@pytest.fixture()
def client() -> Client:
    return Client()


def test_root_redirects_to_docs(client: Client):
    resp = client.get("/")
    assert resp.status_code == 302
    assert resp["Location"] == "/docs"


def test_scalar_docs_and_openapi(client: Client):
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200
    body = docs_resp.content.decode("utf-8")
    assert "Scalar.createApiReference" in body
    assert "/openapi.json" in body

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    spec = openapi_resp.json()
    assert spec["info"]["title"] == "Nanodjango Todo API"
    assert "/todos" in spec["paths"]
    assert "/todos/{todo_id}" in spec["paths"]
    assert "/health" in spec["paths"]
    assert "/ping" in spec["paths"]


def test_system_endpoints(client: Client):
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    health_data = health_resp.json()
    assert health_data["status"] == "ok"
    assert isinstance(health_data["uptimeSeconds"], int)
    assert isinstance(health_data["pythonVersion"], str)

    ping_resp = client.get("/ping")
    assert ping_resp.status_code == 200
    assert ping_resp["Content-Type"].startswith("text/plain")
    assert ping_resp.content.decode("utf-8") == "pong"


def test_seeded_todos_and_filters(client: Client):
    all_resp = client.get("/todos")
    assert all_resp.status_code == 200
    items = all_resp.json()
    assert len(items) == 3
    assert items[0]["title"] == "Update README badges"

    done_resp = client.get("/todos", {"done": "true"})
    assert done_resp.status_code == 200
    assert [item["title"] for item in done_resp.json()] == ["Update README badges"]

    high_resp = client.get("/todos", {"priority": "high"})
    assert high_resp.status_code == 200
    assert [item["title"] for item in high_resp.json()] == ["Deploy release v2.0"]


def test_todo_crud_lifecycle(client: Client):
    # Create (201)
    create_resp = client.post(
        "/todos",
        data=json.dumps({"title": "Write nanodjango tests"}),
        content_type="application/json",
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == "Write nanodjango tests"
    assert created["priority"] == "normal"
    assert created["done"] is False
    todo_id = created["id"]

    # Get by ID (200)
    get_resp = client.get(f"/todos/{todo_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == todo_id

    # Replace via PUT (200)
    put_resp = client.put(
        f"/todos/{todo_id}",
        data=json.dumps(
            {
                "title": "Write full nanodjango tests",
                "priority": "high",
                "done": True,
            }
        ),
        content_type="application/json",
    )
    assert put_resp.status_code == 200
    assert put_resp.json() == {
        "id": todo_id,
        "title": "Write full nanodjango tests",
        "priority": "high",
        "done": True,
    }

    # Partial update via PATCH (200)
    patch_resp = client.patch(
        f"/todos/{todo_id}",
        data=json.dumps({"done": False}),
        content_type="application/json",
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json() == {
        "id": todo_id,
        "title": "Write full nanodjango tests",
        "priority": "high",
        "done": False,
    }

    # Delete (204)
    del_resp = client.delete(f"/todos/{todo_id}")
    assert del_resp.status_code == 204
    assert del_resp.content == b""

    # Get deleted -> 404
    missing_resp = client.get(f"/todos/{todo_id}")
    assert missing_resp.status_code == 404
    assert missing_resp.json() == {"error": "Todo not found", "status": 404}


def test_validation_rejects_unknown_fields_and_invalid_payloads(client: Client):
    # Unknown field rejected (DisallowUnknownFields parity)
    extra_resp = client.post(
        "/todos",
        data=json.dumps({"title": "Valid title", "unknownField": 123}),
        content_type="application/json",
    )
    assert extra_resp.status_code == 422

    # Short title rejected
    short_resp = client.post(
        "/todos",
        data=json.dumps({"title": "ab"}),
        content_type="application/json",
    )
    assert short_resp.status_code == 422

    # Invalid priority rejected
    bad_prio_resp = client.get("/todos", {"priority": "urgent"})
    assert bad_prio_resp.status_code == 422
