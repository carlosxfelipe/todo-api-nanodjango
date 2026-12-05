"""Single-file Todo API built with nanodjango, Django Ninja, and Scalar."""

from __future__ import annotations

import os
import platform
import time
from enum import StrEnum

from django.db import connection, models
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.http import HttpResponse
from django.shortcuts import redirect
from nanodjango import Django

STARTED_AT = time.monotonic()

app = Django(
    DEBUG=os.getenv("DEBUG", "True").lower() in ("1", "true", "yes"),
    SECRET_KEY=os.getenv("SECRET_KEY", "django-insecure-nanodjango-dev-key"),
    ALLOWED_HOSTS=os.getenv("ALLOWED_HOSTS", "*").split(","),
    EXTRA_APPS=["corsheaders"],
    MIDDLEWARE=lambda m: ["corsheaders.middleware.CorsMiddleware"] + m,
    CORS_ALLOW_ALL_ORIGINS=True,
    LANGUAGE_CODE="pt-br",
    TIME_ZONE="America/Fortaleza",
    USE_I18N=True,
    USE_TZ=True,
    STATICFILES_DIRS=[],
)

# Django Ninja and Scalar read Django settings on import, so they must be
# imported after `app = Django(...)` configures settings.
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
    description="Simple API for managing todo items.",
    docs=ScalarViewer(
        ScalarConfig(
            title="Nanodjango Todo API",
            openapi_url="/openapi.json",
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


@app.route("")
def root_redirect(request):
    """Redirect root URL to Scalar API documentation."""
    return redirect("/docs")


app.route("", include=api.urls)


if __name__ == "__main__":
    app.invoke(default="run 0.0.0.0:3000")
