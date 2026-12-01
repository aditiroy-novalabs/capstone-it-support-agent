"""Request-scoped correlation ID, so events from agents and adapters join their request."""

from __future__ import annotations

from contextvars import ContextVar


current_interaction: ContextVar[str | None] = ContextVar("current_interaction", default=None)
