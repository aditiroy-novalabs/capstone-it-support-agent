"""Bounded plan state for a session: ordered steps, each confirmed and run once."""

from __future__ import annotations


MAX_PLAN_STEPS = 3


def new_plan(steps: list[dict]) -> dict:
	"""Start a bounded plan; every step waits for its own confirmation."""
	if not 1 <= len(steps) <= MAX_PLAN_STEPS:
		raise ValueError("Plan exceeds the allowed step count")
	return {"steps": [{"proposal": step, "status": "pending"} for step in steps]}


def current_step(plan: dict) -> int | None:
	return next((index for index, step in enumerate(plan["steps"]) if step["status"] == "pending"), None)


def record_result(plan: dict, succeeded: bool) -> None:
	"""Mark the current step; a failure stops the plan so no dependent step runs."""
	index = current_step(plan)
	if index is None:
		return
	plan["steps"][index]["status"] = "completed" if succeeded else "failed"
	if not succeeded:
		cancel_remaining(plan, "not run")


def cancel_remaining(plan: dict, status: str = "cancelled") -> None:
	for step in plan["steps"]:
		if step["status"] == "pending":
			step["status"] = status
