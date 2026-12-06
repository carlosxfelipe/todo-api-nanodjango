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


def test_root_renders_inertia_todos_page(client: Client):
    html_resp = client.get("/")
    assert html_resp.status_code == 200
    body = html_resp.content.decode("utf-8")
    assert 'data-page="app"' in body
    assert "/static/build/assets/app-" in body
    assert ".css" in body
    assert ".js" in body

    inertia_resp = client.get("/", HTTP_X_INERTIA="true")
    assert inertia_resp.status_code == 200
    assert inertia_resp["X-Inertia"] == "true"
    page = inertia_resp.json()
    assert page["component"] == "Todos/Index"
    todos = page["props"]["todos"]
    assert len(todos) == 3
    assert todos[0]["title"] == "Deploy release v2.0"


def test_inertia_web_todo_crud_and_validation(client: Client):
    # Invalid payload sets Inertia session errors and redirects back
    invalid_resp = client.post(
        "/web/todos",
        data=json.dumps({"title": "ab", "priority": "normal"}),
        content_type="application/json",
        HTTP_X_INERTIA="true",
    )
    assert invalid_resp.status_code == 302
    assert invalid_resp["Location"] == "/"

    error_page = client.get("/", HTTP_X_INERTIA="true").json()
    assert error_page["props"]["errors"]["title"] == (
        "Title must be at least 3 characters."
    )

    # Create via Inertia web route
    create_resp = client.post(
        "/web/todos",
        data=json.dumps({"title": "Build Inertia UI", "priority": "high"}),
        content_type="application/json",
        HTTP_X_INERTIA="true",
    )
    assert create_resp.status_code == 302
    assert create_resp["Location"] == "/"

    after_create = client.get("/", HTTP_X_INERTIA="true").json()
    assert after_create["flash"]["messages"] == [
        {"level": "success", "message": "Task created."}
    ]
    created = next(
        item
        for item in after_create["props"]["todos"]
        if item["title"] == "Build Inertia UI"
    )
    todo_id = created["id"]
    assert created["priority"] == "high"
    assert created["done"] is False

    # Update via PATCH -> 303 See Other for Inertia
    patch_resp = client.patch(
        f"/web/todos/{todo_id}",
        data=json.dumps({"done": True, "title": "Ship Inertia UI"}),
        content_type="application/json",
        HTTP_X_INERTIA="true",
    )
    assert patch_resp.status_code == 303
    assert patch_resp["Location"] == "/"

    after_patch = client.get("/", HTTP_X_INERTIA="true").json()
    assert after_patch["flash"]["messages"] == [
        {"level": "success", "message": "Task updated."}
    ]
    updated = next(
        item for item in after_patch["props"]["todos"] if item["id"] == todo_id
    )
    assert updated["title"] == "Ship Inertia UI"
    assert updated["done"] is True

    # Delete via DELETE -> 303 See Other for Inertia
    delete_resp = client.delete(
        f"/web/todos/{todo_id}",
        HTTP_X_INERTIA="true",
    )
    assert delete_resp.status_code == 303
    assert delete_resp["Location"] == "/"

    after_delete = client.get("/", HTTP_X_INERTIA="true").json()
    assert after_delete["flash"]["messages"] == [
        {"level": "success", "message": "Task deleted."}
    ]
    assert all(item["id"] != todo_id for item in after_delete["props"]["todos"])


def test_scalar_docs_and_openapi(client: Client):
    redirect_resp = client.get("/docs")
    assert redirect_resp.status_code == 302
    assert redirect_resp["Location"] == "/api/v1/docs"

    docs_resp = client.get("/api/v1/docs")
    assert docs_resp.status_code == 200
    body = docs_resp.content.decode("utf-8")
    assert "Scalar.createApiReference" in body
    assert "/api/v1/openapi.json" in body

    openapi_resp = client.get("/api/v1/openapi.json")
    assert openapi_resp.status_code == 200
    spec = openapi_resp.json()
    assert spec["info"]["title"] == "Nanodjango Todo API"
    assert "/api/v1/todos" in spec["paths"]
    assert "/api/v1/todos/{todo_id}" in spec["paths"]
    assert "/api/v1/health" in spec["paths"]
    assert "/api/v1/ping" in spec["paths"]


def test_system_endpoints(client: Client):
    health_resp = client.get("/api/v1/health")
    assert health_resp.status_code == 200
    health_data = health_resp.json()
    assert health_data["status"] == "ok"
    assert isinstance(health_data["uptimeSeconds"], int)
    assert isinstance(health_data["pythonVersion"], str)

    ping_resp = client.get("/api/v1/ping")
    assert ping_resp.status_code == 200
    assert ping_resp["Content-Type"].startswith("text/plain")
    assert ping_resp.content.decode("utf-8") == "pong"


def test_seeded_todos_and_filters(client: Client):
    assert client.get("/todos").status_code == 404

    all_resp = client.get("/api/v1/todos")
    assert all_resp.status_code == 200
    items = all_resp.json()
    assert len(items) == 3
    assert items[0]["title"] == "Update README badges"

    done_resp = client.get("/api/v1/todos", {"done": "true"})
    assert done_resp.status_code == 200
    assert [item["title"] for item in done_resp.json()] == ["Update README badges"]

    high_resp = client.get("/api/v1/todos", {"priority": "high"})
    assert high_resp.status_code == 200
    assert [item["title"] for item in high_resp.json()] == ["Deploy release v2.0"]


def test_todo_crud_lifecycle(client: Client):
    # Create (201)
    create_resp = client.post(
        "/api/v1/todos",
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
    get_resp = client.get(f"/api/v1/todos/{todo_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == todo_id

    # Replace via PUT (200)
    put_resp = client.put(
        f"/api/v1/todos/{todo_id}",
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
        f"/api/v1/todos/{todo_id}",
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
    del_resp = client.delete(f"/api/v1/todos/{todo_id}")
    assert del_resp.status_code == 204
    assert del_resp.content == b""

    # Get deleted -> 404
    missing_resp = client.get(f"/api/v1/todos/{todo_id}")
    assert missing_resp.status_code == 404
    assert missing_resp.json() == {"error": "Todo not found", "status": 404}


def test_validation_rejects_unknown_fields_and_invalid_payloads(client: Client):
    # Unknown field rejected (DisallowUnknownFields parity)
    extra_resp = client.post(
        "/api/v1/todos",
        data=json.dumps({"title": "Valid title", "unknownField": 123}),
        content_type="application/json",
    )
    assert extra_resp.status_code == 422

    # Short title rejected
    short_resp = client.post(
        "/api/v1/todos",
        data=json.dumps({"title": "ab"}),
        content_type="application/json",
    )
    assert short_resp.status_code == 422

    # Invalid priority rejected
    bad_prio_resp = client.get("/api/v1/todos", {"priority": "urgent"})
    assert bad_prio_resp.status_code == 422
