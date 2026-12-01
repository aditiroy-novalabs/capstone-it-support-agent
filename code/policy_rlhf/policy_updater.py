"""Turn reviewed feedback into versioned policy proposals; nothing is published without a policy admin."""

from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from policy_rlhf.feedback_collector import FEEDBACK_FILE, load_feedback
from policy_rlhf.policy_checker import MAX_TOPIC_TERMS, POLICY_FILE, _validate_rule, load_policy


REVIEW_FILE = Path(__file__).resolve().parents[1] / "data" / "policy" / "review_queue.jsonl"
HISTORY_DIR = Path(__file__).resolve().parents[1] / "data" / "policy" / "history"
APPROVER_ROLE = "policy_admin"
CONCISE_ANSWER_WORDS = 80
DECLINE_MESSAGE = (
	"Questions about {topic} are not covered by the approved knowledge base, so I can't answer them reliably. "
	"Please contact your Sales Operations or HR team for this information."
)


def _read_queue(path: Path) -> list[dict]:
	if not path.exists():
		return []
	with path.open(encoding="utf-8") as source:
		return [json.loads(line) for line in source if line.strip()]


def _write_queue(proposals: list[dict], path: Path) -> None:
	path.parent.mkdir(parents=True, exist_ok=True)
	temporary = path.with_suffix(".tmp")
	temporary.write_text("".join(json.dumps(item, separators=(",", ":")) + "\n" for item in proposals), encoding="utf-8")
	os.replace(temporary, path)


def _candidate_rules(feedback: list[dict], min_reports: int) -> list[tuple[dict, list[str], str]]:
	"""Derive rules from repeated negative feedback; each returns (rule, feedback_refs, rationale)."""
	negative = [item for item in feedback if item["rating"] <= 2]
	liked_terms = {term for item in feedback if item["rating"] >= 4 for term in item.get("topic_terms", [])}
	candidates = []

	incorrect = [item for item in negative if item["reason"] == "incorrect" and item.get("route") == "knowledge"]
	counts = Counter(term for item in incorrect for term in set(item.get("topic_terms", [])))
	# A term also seen in well-rated answers is not a knowledge gap, so it is never proposed for declining.
	terms = [term for term, count in counts.most_common() if count >= min_reports and term not in liked_terms][:MAX_TOPIC_TERMS]
	if terms:
		refs = [item["feedback_id"] for item in incorrect if set(item.get("topic_terms", [])) & set(terms)]
		rule = {
			"id": f"decline-{terms[0]}", "type": "decline_topic", "terms": terms,
			"message": DECLINE_MESSAGE.format(topic=" / ".join(terms)), "reason_code": "TOPIC_NOT_IN_KNOWLEDGE_BASE",
		}
		candidates.append((rule, refs, f"{len(refs)} answers about '{', '.join(terms)}' were rated incorrect, and no well-rated answer used these terms."))

	too_long = [item for item in negative if item["reason"] == "too_long"]
	if len(too_long) >= min_reports:
		rule = {"id": "concise-answers", "type": "answer_style", "max_words": CONCISE_ANSWER_WORDS, "reason_code": "ANSWERS_TOO_LONG"}
		candidates.append((rule, [item["feedback_id"] for item in too_long], f"{len(too_long)} answers were rated too long."))
	return candidates


def propose_from_feedback(
	min_reports: int = 2, feedback_path: Path = FEEDBACK_FILE, policy_path: Path = POLICY_FILE, queue_path: Path = REVIEW_FILE,
) -> list[dict]:
	"""Stage new rule proposals for human review; existing rules and pending proposals are not repeated."""
	policy = load_policy(policy_path)
	queue = _read_queue(queue_path)
	existing = {rule.get("id") for rule in policy.rules} | {item["rule"]["id"] for item in queue if item["status"] == "pending_review"}
	staged = []
	for rule, refs, rationale in _candidate_rules(load_feedback(feedback_path), min_reports):
		if rule["id"] in existing:
			continue
		_validate_rule(rule)
		staged.append({
			"proposal_id": uuid4().hex[:12], "created_at": datetime.now(timezone.utc).isoformat(), "status": "pending_review",
			"base_policy_version": policy.version, "rule": rule, "feedback_refs": refs[:20], "rationale": rationale,
		})
	if staged:
		_write_queue(queue + staged, queue_path)
	return staged


def get_proposal(proposal_id: str, queue_path: Path = REVIEW_FILE) -> dict:
	match = next((item for item in _read_queue(queue_path) if item["proposal_id"] == proposal_id), None)
	if match is None:
		raise KeyError(f"No proposal {proposal_id}")
	return match


def policy_with_rule(rule: dict, policy_path: Path = POLICY_FILE) -> dict:
	"""The policy document that would result from adding this rule (not published)."""
	with policy_path.open(encoding="utf-8") as source:
		document = json.load(source)
	document["rules"] = [item for item in document["rules"] if item.get("id") != rule["id"]] + [rule]
	return document


def _bump(version: str) -> str:
	major, minor, _ = (int(part) for part in version.split("."))
	return f"{major}.{minor + 1}.0"


def approve(
	proposal_id: str, approved_by_role: str, rule_override: dict | None = None,
	policy_path: Path = POLICY_FILE, queue_path: Path = REVIEW_FILE, history_dir: Path = HISTORY_DIR,
) -> str:
	"""Publish an approved proposal as a new policy version; the previous version is kept for rollback."""
	if approved_by_role != APPROVER_ROLE:
		raise PermissionError("Only a policy administrator may approve a policy change")
	queue = _read_queue(queue_path)
	proposal = next((item for item in queue if item["proposal_id"] == proposal_id), None)
	if proposal is None or proposal["status"] != "pending_review":
		raise ValueError("Proposal is not pending review")
	rule = {**proposal["rule"], **(rule_override or {})}
	if rule["type"] == "decline_topic" and rule_override and "terms" in rule_override:
		rule["message"] = DECLINE_MESSAGE.format(topic=" / ".join(rule["terms"]))
	_validate_rule(rule)
	current = load_policy(policy_path)
	document = policy_with_rule(rule, policy_path)
	document["policy_version"] = _bump(current.version)
	document["change"] = {
		"change_id": f"FBK-{proposal_id}", "approved_by_role": approved_by_role,
		"approved_at": datetime.now(timezone.utc).isoformat(), "feedback_refs": proposal["feedback_refs"],
		"previous_version": current.version, "summary": proposal["rationale"],
	}
	history_dir.mkdir(parents=True, exist_ok=True)
	(history_dir / f"policy-{current.version}.json").write_text(policy_path.read_text(encoding="utf-8"), encoding="utf-8")
	temporary = policy_path.with_suffix(".tmp")
	temporary.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
	load_policy(temporary)
	os.replace(temporary, policy_path)
	proposal.update({"status": "approved", "approved_policy_version": document["policy_version"], "rule": rule})
	_write_queue(queue, queue_path)
	return document["policy_version"]


def reject(proposal_id: str, rejected_by_role: str, queue_path: Path = REVIEW_FILE) -> None:
	if rejected_by_role != APPROVER_ROLE:
		raise PermissionError("Only a policy administrator may reject a policy change")
	queue = _read_queue(queue_path)
	proposal = next((item for item in queue if item["proposal_id"] == proposal_id and item["status"] == "pending_review"), None)
	if proposal is None:
		raise ValueError("Proposal is not pending review")
	proposal["status"] = "rejected"
	_write_queue(queue, queue_path)


def rollback(approved_by_role: str, policy_path: Path = POLICY_FILE, history_dir: Path = HISTORY_DIR) -> str:
	"""Restore the policy version that the current one replaced."""
	if approved_by_role != APPROVER_ROLE:
		raise PermissionError("Only a policy administrator may roll back the policy")
	with policy_path.open(encoding="utf-8") as source:
		previous = json.load(source).get("change", {}).get("previous_version")
	backup = history_dir / f"policy-{previous}.json"
	if not previous or not backup.exists():
		raise ValueError("No earlier policy version to restore")
	load_policy(backup)
	temporary = policy_path.with_suffix(".tmp")
	temporary.write_text(backup.read_text(encoding="utf-8"), encoding="utf-8")
	os.replace(temporary, policy_path)
	return previous
