"""Single-file Todo API & Inertia React app built with nanodjango and Scalar."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import time
from enum import StrEnum
from html import escape
from pathlib import Path

from django.contrib import messages
from django.db import connection, models
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.http import HttpResponse, HttpResponseNotFound
from django.shortcuts import redirect
from django.views.decorators.http import require_http_methods
from nanodjango import Django

BASE_DIR = Path(__file__).resolve().parent
STATIC_BUILD_DIR = BASE_DIR / "static" / "build"
MANIFEST_PATH = STATIC_BUILD_DIR / "manifest.json"
STARTED_AT = time.monotonic()


def _resolve_inertia_version() -> str:
    """Return a cache-busting asset version for Inertia protocol checks."""
    if os.getenv("VITE_DEV_SERVER"):
        return "dev"
    if MANIFEST_PATH.is_file():
        return hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest()[:12]
    return "1.0"


app = Django(
    DEBUG=os.getenv("DEBUG", "True").lower() in ("1", "true", "yes"),
    SECRET_KEY=os.getenv("SECRET_KEY", "django-insecure-nanodjango-dev-key"),
    ALLOWED_HOSTS=os.getenv("ALLOWED_HOSTS", "*").split(","),
    EXTRA_APPS=["corsheaders", "inertia"],
    MIDDLEWARE=lambda m: [
        "corsheaders.middleware.CorsMiddleware",
        *m,
        "inertia.middleware.InertiaMiddleware",
    ],
    CORS_ALLOW_ALL_ORIGINS=True,
    INERTIA_LAYOUT="app.html",
    INERTIA_VERSION=_resolve_inertia_version(),
    LANGUAGE_CODE="pt-br",
    TIME_ZONE="America/Fortaleza",
    USE_I18N=True,
    USE_TZ=True,
    STATICFILES_DIRS=[BASE_DIR / "static"],
    WHITENOISE_USE_FINDERS=True,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)

# Django Ninja, Inertia, and Scalar read Django settings on import, so they
# must be imported after `app = Django(...)` configures settings.
from inertia import render as inertia_render  # noqa: E402
from inertia import share as inertia_share  # noqa: E402
from ninja import NinjaAPI, Path, Query, Schema, Status  # noqa: E402
from pydantic import ConfigDict, Field  # noqa: E402
from scalar_ninja import Layout, ScalarConfig, ScalarViewer, Theme  # noqa: E402


class Priority(models.TextChoices):
    """Allowed priority choices stored in SQLite."""

    LOW = "low", "Low"
    NORMAL = "normal", "Normal"
    HIGH = "high", "High"


@app.admin(
    list_display=("id", "title", "priority", "done"),
    list_filter=("priority", "done"),
    search_fields=("title",),
)
class Todo(models.Model):
    """Todo item persisted via Django ORM and exposed in Django Admin."""

    title = models.CharField(max_length=255)
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.NORMAL,
    )
    done = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.title


SEED_TODOS = (
    {"title": "Update README badges", "priority": Priority.LOW, "done": True},
    {"title": "Review pull requests", "priority": Priority.NORMAL, "done": False},
    {"title": "Deploy release v2.0", "priority": Priority.HIGH, "done": False},
)


@receiver(post_migrate)
def seed_initial_todos(sender, **kwargs) -> None:
    """Populate initial sample todos once after migrations run."""
    if sender.name != "django.contrib.contenttypes":
        return
    if (
        Todo._meta.db_table in connection.introspection.table_names()
        and not Todo.objects.exists()
    ):
        Todo.objects.bulk_create([Todo(**item) for item in SEED_TODOS])


class PriorityLevel(StrEnum):
    """OpenAPI enum matching gota's priority values."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class TodoFilter(Schema):
    """Optional query filters for listing todos."""

    done: bool | None = Field(default=None, description="Filter by completion status")
    priority: PriorityLevel | None = Field(
        default=None,
        description="Filter by task priority",
    )


class CreateTodoIn(Schema):
    """Payload for creating a new todo item."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        ...,
        min_length=3,
        description="Task title",
        examples=["Review pull requests"],
    )
    priority: PriorityLevel = Field(
        default=PriorityLevel.NORMAL,
        description="Task priority",
        examples=["high"],
    )


class UpdateTodoIn(Schema):
    """Payload for fully replacing an existing todo item (PUT)."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        ...,
        min_length=3,
        description="Task title",
        examples=["Review pull requests"],
    )
    priority: PriorityLevel = Field(
        ...,
        description="Task priority",
        examples=["high"],
    )
    done: bool = Field(
        ...,
        description="Completion status",
        examples=[True],
    )


class PatchTodoIn(Schema):
    """Payload for partially updating an existing todo item (PATCH)."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(
        default=None,
        min_length=3,
        description="Updated task title",
        examples=["Deploy release v2.1"],
    )
    priority: PriorityLevel | None = Field(
        default=None,
        description="Updated task priority",
        examples=["high"],
    )
    done: bool | None = Field(
        default=None,
        description="Updated completion status",
        examples=[True],
    )


class TodoOut(Schema):
    """Serialized todo response."""

    id: int = Field(..., description="Todo ID", examples=[1])
    title: str = Field(..., description="Task title", examples=["Review pull requests"])
    priority: PriorityLevel = Field(
        ...,
        description="Task priority",
        examples=["normal"],
    )
    done: bool = Field(..., description="Completion status", examples=[False])


class ErrorOut(Schema):
    """Standard JSON error payload."""

    error: str
    status: int


class HealthStatusOut(Schema):
    """Service liveness and runtime metadata."""

    status: str = Field(..., description="Service health state", examples=["ok"])
    uptimeSeconds: int = Field(
        ...,
        description="Process uptime in seconds",
        examples=[42],
    )
    pythonVersion: str = Field(
        ...,
        description="Python runtime version",
        examples=["3.14.3"],
    )


def _not_found(message: str = "Todo not found") -> Status[dict[str, object]]:
    return Status(404, {"error": message, "status": 404})


def _get_todo_or_none(todo_id: int) -> Todo | None:
    return Todo.objects.filter(id=todo_id).first()


api = NinjaAPI(
    title="Nanodjango Todo API",
    version="1.0.0",
    urls_namespace="api-v1",
    description="Simple API for managing todo items.",
    docs=ScalarViewer(
        ScalarConfig(
            title="Nanodjango Todo API",
            openapi_url="/api/v1/openapi.json",
            layout=Layout.CLASSIC,
            theme=Theme.DEFAULT,
        )
    ),
)


@api.get(
    "/todos",
    response=list[TodoOut],
    tags=["Todos"],
    summary="List all todos",
    description=(
        "Returns all todo items in the store, with optional filtering by "
        "completion status and priority."
    ),
)
def list_todos(request, filters: Query[TodoFilter]):
    qs = Todo.objects.all()
    if filters.done is not None:
        qs = qs.filter(done=filters.done)
    if filters.priority is not None:
        qs = qs.filter(priority=filters.priority.value)
    return qs


@api.get(
    "/todos/{todo_id}",
    response={200: TodoOut, 404: ErrorOut},
    tags=["Todos"],
    summary="Get todo by ID",
    description="Retrieves a single todo item by its unique identifier.",
)
def get_todo(request, todo_id: int = Path(..., ge=1, description="Todo identifier")):
    todo = _get_todo_or_none(todo_id)
    if todo is None:
        return _not_found()
    return Status(200, todo)


@api.post(
    "/todos",
    response={201: TodoOut},
    tags=["Todos"],
    summary="Create a new todo",
    description="Validates the input payload and creates a new todo item.",
)
def create_todo(request, payload: CreateTodoIn):
    todo = Todo.objects.create(
        title=payload.title,
        priority=payload.priority.value,
        done=False,
    )
    return Status(201, todo)


@api.put(
    "/todos/{todo_id}",
    response={200: TodoOut, 404: ErrorOut},
    tags=["Todos"],
    summary="Replace a todo",
    description="Validates the full payload and replaces an existing todo item.",
)
def update_todo(
    request,
    payload: UpdateTodoIn,
    todo_id: int = Path(..., ge=1, description="Todo identifier"),
):
    todo = _get_todo_or_none(todo_id)
    if todo is None:
        return _not_found()
    todo.title = payload.title
    todo.priority = payload.priority.value
    todo.done = payload.done
    todo.save()
    return Status(200, todo)


@api.patch(
    "/todos/{todo_id}",
    response={200: TodoOut, 404: ErrorOut},
    tags=["Todos"],
    summary="Partially update a todo",
    description="Updates only the provided fields of an existing todo item.",
)
def patch_todo(
    request,
    payload: PatchTodoIn,
    todo_id: int = Path(..., ge=1, description="Todo identifier"),
):
    todo = _get_todo_or_none(todo_id)
    if todo is None:
        return _not_found()

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is None:
            continue
        if isinstance(value, StrEnum):
            value = value.value
        setattr(todo, field, value)

    if updates:
        todo.save()
    return Status(200, todo)


@api.delete(
    "/todos/{todo_id}",
    response={204: None, 404: ErrorOut},
    tags=["Todos"],
    summary="Delete a todo",
    description="Deletes an existing todo item by its unique identifier.",
)
def delete_todo(request, todo_id: int = Path(..., ge=1, description="Todo identifier")):
    todo = _get_todo_or_none(todo_id)
    if todo is None:
        return _not_found()
    todo.delete()
    return Status(204, None)


@api.get(
    "/health",
    response=HealthStatusOut,
    tags=["System"],
    summary="Service health check",
    description="Returns service liveness and runtime uptime.",
)
def health_check(request):
    return {
        "status": "ok",
        "uptimeSeconds": int(time.monotonic() - STARTED_AT),
        "pythonVersion": platform.python_version(),
    }


@api.get(
    "/ping",
    response={200: str},
    tags=["System"],
    summary="Ping endpoint",
    description="Plain-text pong response exposed in OpenAPI and Scalar.",
)
def ping(request):
    return HttpResponse("pong", content_type="text/plain; charset=utf-8")


def _vite_head_tags() -> str:
    """Build script and stylesheet tags for Vite dev server or built manifest."""
    dev_server = os.getenv("VITE_DEV_SERVER", "").rstrip("/")
    if dev_server:
        safe_origin = escape(dev_server, quote=True)
        refresh_url = f"{safe_origin}/@react-refresh"
        client_url = f"{safe_origin}/@vite/client"
        entry_url = f"{safe_origin}/resources/js/app.tsx"
        return "\n        ".join(
            [
                '<script type="module">',
                f'            import RefreshRuntime from "{refresh_url}";',
                "            RefreshRuntime.injectIntoGlobalHook(window);",
                "            window.$RefreshReg$ = () => {};",
                "            window.$RefreshSig$ = () => (type) => type;",
                "            window.__vite_plugin_react_preamble_installed__ = true;",
                "        </script>",
                f'<script type="module" src="{client_url}"></script>',
                f'<script type="module" src="{entry_url}"></script>',
            ]
        )

    if not MANIFEST_PATH.is_file():
        return ""

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entry = manifest.get("resources/js/app.tsx")
    if not isinstance(entry, dict):
        return ""

    tags: list[str] = []
    for css_file in entry.get("css", []):
        href = f"/static/build/{escape(css_file, quote=True)}"
        tags.append(f'<link rel="stylesheet" href="{href}">')
    js_file = entry.get("file")
    if isinstance(js_file, str):
        src = f"/static/build/{escape(js_file, quote=True)}"
        tags.append(f'<script type="module" src="{src}"></script>')
    return "\n        ".join(tags)


def _serialize_todo(todo: Todo) -> dict[str, object]:
    """Serialize a Todo model instance for Inertia page props."""
    return {
        "id": todo.id,
        "title": todo.title,
        "priority": todo.priority,
        "done": todo.done,
    }


def _parse_web_payload(request) -> dict[str, object]:
    """Parse JSON or form-encoded payloads sent by Inertia visits."""
    if request.content_type == "application/json" and request.body:
        data = json.loads(request.body.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    return dict(request.POST.items())


def _validate_title(value: object) -> tuple[str | None, str | None]:
    if not isinstance(value, str) or not value.strip():
        return None, "Title is required."
    title = value.strip()
    if len(title) < 3:
        return None, "Title must be at least 3 characters."
    if len(title) > 255:
        return None, "Title must be at most 255 characters."
    return title, None


def _validate_priority(value: object) -> tuple[str | None, str | None]:
    allowed = {choice.value for choice in Priority}
    if not isinstance(value, str) or value not in allowed:
        return None, "Priority must be low, normal, or high."
    return value, None


@app.route("")
@require_http_methods(["GET"])
def todo_index(request):
    """Render the Inertia React Todo page."""
    errors = request.session.pop("_inertia_errors", None)
    if isinstance(errors, dict) and errors:
        inertia_share(request, errors=errors)

    items = [_serialize_todo(todo) for todo in Todo.objects.order_by("-id")]
    return inertia_render(
        request,
        "Todos/Index",
        props={"todos": items},
        template_data={"vite_head": _vite_head_tags()},
    )


@app.route("web/todos")
@require_http_methods(["POST"])
def todo_web_store(request):
    """Create a todo from the Inertia frontend and redirect back with a flash toast."""
    payload = _parse_web_payload(request)
    errors: dict[str, str] = {}

    title, title_err = _validate_title(payload.get("title"))
    if title_err:
        errors["title"] = title_err

    raw_priority = payload.get("priority")
    if raw_priority is None or raw_priority == "":
        priority = Priority.NORMAL.value
    else:
        priority, priority_err = _validate_priority(raw_priority)
        if priority_err:
            errors["priority"] = priority_err

    if errors:
        request.session["_inertia_errors"] = errors
        return redirect("/")

    Todo.objects.create(title=title, priority=priority, done=False)
    messages.success(request, "Task created.")
    return redirect("/")


@app.route("web/todos/<int:todo_id>")
@require_http_methods(["PATCH", "DELETE"])
def todo_web_item(request, todo_id: int):
    """Update or delete a todo from the Inertia frontend and redirect back."""
    todo = _get_todo_or_none(todo_id)
    if todo is None:
        return HttpResponseNotFound("Todo not found")

    if request.method == "DELETE":
        todo.delete()
        messages.success(request, "Task deleted.")
        return redirect("/")

    payload = _parse_web_payload(request)
    errors: dict[str, str] = {}
    changed = False

    if "title" in payload:
        title, title_err = _validate_title(payload.get("title"))
        if title_err:
            errors["title"] = title_err
        elif title is not None:
            todo.title = title
            changed = True

    if "priority" in payload:
        priority, priority_err = _validate_priority(payload.get("priority"))
        if priority_err:
            errors["priority"] = priority_err
        elif priority is not None:
            todo.priority = priority
            changed = True

    if "done" in payload:
        done = payload.get("done")
        if isinstance(done, bool):
            todo.done = done
            changed = True
        else:
            errors["done"] = "Done must be a boolean."

    if errors:
        request.session["_inertia_errors"] = errors
        return redirect("/")

    if changed:
        todo.save()
    messages.success(request, "Task updated.")
    return redirect("/")


@app.route("docs")
@require_http_methods(["GET"])
def docs_redirect(request):
    """Redirect root /docs to the versioned v1 API documentation."""
    return redirect("/api/v1/docs")


app.route("api/v1/", include=api.urls)


if __name__ == "__main__":
    app.invoke(default="run 0.0.0.0:3000")
