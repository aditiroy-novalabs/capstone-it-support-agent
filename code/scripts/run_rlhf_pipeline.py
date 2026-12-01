"""Review feedback, propose policy changes, compare behaviour before and after, and publish on approval."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from policy_rlhf.feedback_collector import load_feedback
from policy_rlhf.policy_checker import POLICY_FILE, load_policy
from evaluation.policy_comparison import compare_proposal
from policy_rlhf.policy_updater import REVIEW_FILE, _read_queue, approve, propose_from_feedback, reject, rollback


def evaluate(proposal_id: str) -> dict:
	"""Run the fixed cases under the current policy and under the policy the proposal would produce."""
	result = compare_proposal(proposal_id)
	proposal = result["proposal"]
	print(f"Proposal {proposal_id}: {proposal['rule']['type']} {proposal['rule']['id']}")
	print("| Case | Expected | Before | After | Words before | Words after |")
	print("|---|---|---|---|---:|---:|")
	mark = lambda item: ("✓ " if item["passed"] else "✗ ") + item["got"]
	for row in result["rows"]:
		old, new = row["before"], row["after"]
		print(f"| {old['input']} | {old['expected']} | {mark(old)} | {mark(new)} | {old['words']} | {new['words']} |")
	print(f"\nPassed before: {result['before_passed']}/{result['cases']}; after: {result['after_passed']}/{result['cases']}; regressions: {result['regressions'] or 'none'}")
	return result


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	commands = parser.add_subparsers(dest="command", required=True)
	commands.add_parser("status", help="Show the policy version, feedback counts and the review queue")
	propose = commands.add_parser("propose", help="Stage policy proposals from repeated negative feedback")
	propose.add_argument("--min-reports", type=int, default=2)
	for name in ("evaluate", "approve", "reject"):
		command = commands.add_parser(name)
		command.add_argument("proposal_id")
		if name != "evaluate":
			command.add_argument("--role", required=True, help="Reviewer role; only policy_admin may decide")
		if name == "approve":
			command.add_argument("--terms", nargs="+", help="Reviewer-edited topic terms for a decline_topic rule")
	rollback_command = commands.add_parser("rollback", help="Restore the previous policy version")
	rollback_command.add_argument("--role", required=True)
	arguments = parser.parse_args()

	if arguments.command == "status":
		policy = load_policy()
		feedback = load_feedback()
		print(f"Policy version {policy.version}; rules: {[rule.get('id', rule.get('intent')) for rule in policy.rules] or 'none'}")
		print(f"Feedback records: {len(feedback)} ({sum(item['rating'] <= 2 for item in feedback)} negative)")
		for item in _read_queue(REVIEW_FILE):
			print(f"  {item['proposal_id']} [{item['status']}] {item['rule']['type']} {item['rule']['id']}: {item['rationale']}")
	elif arguments.command == "propose":
		staged = propose_from_feedback(arguments.min_reports)
		for item in staged:
			print(f"Staged {item['proposal_id']}: {json.dumps(item['rule'])}\n  Why: {item['rationale']}")
		if not staged:
			print("No new proposals: not enough repeated negative feedback, or the rule already exists.")
	elif arguments.command == "evaluate":
		evaluate(arguments.proposal_id)
	elif arguments.command == "approve":
		override = {"terms": arguments.terms} if arguments.terms else None
		print(f"Published policy version {approve(arguments.proposal_id, arguments.role, override)}")
	elif arguments.command == "reject":
		reject(arguments.proposal_id, arguments.role)
		print(f"Rejected {arguments.proposal_id}")
	elif arguments.command == "rollback":
		print(f"Restored policy version {rollback(arguments.role)}")


if __name__ == "__main__":
	main()
