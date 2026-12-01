"""Focused tests for the demo authentication boundary."""

import json
import tempfile
import unittest
from pathlib import Path

from app.authentication import authenticate


class AuthenticationTests(unittest.TestCase):
	def test_valid_credentials_resolve_profile(self) -> None:
		user = authenticate("3000", "3000")

		self.assertIsNotNone(user)
		self.assertEqual(user.name, "Casey Example")
		self.assertEqual(user.department, "Finance")

	def test_unknown_employee_and_mismatched_password_are_denied(self) -> None:
		self.assertIsNone(authenticate("9999", "9999"))
		self.assertIsNone(authenticate("3000", "wrong"))

	def test_inactive_employee_is_denied(self) -> None:
		with tempfile.TemporaryDirectory() as temporary_directory:
			fixture_path = Path(temporary_directory) / "employees.json"
			fixture_path.write_text(
				json.dumps(
					{
						"sampleOnly": True,
						"employees": [
							{
								"employeeId": "3000",
								"name": "Casey Example",
								"department": "Finance",
								"role": "Finance Manager",
								"managerId": None,
								"active": False,
							}
						],
					}
				),
				encoding="utf-8",
			)

			self.assertIsNone(authenticate("3000", "3000", fixture_path))

	def test_invalid_fixture_fails_closed(self) -> None:
		with tempfile.TemporaryDirectory() as temporary_directory:
			fixture_path = Path(temporary_directory) / "employees.json"
			fixture_path.write_text("{}", encoding="utf-8")

			self.assertIsNone(authenticate("3000", "3000", fixture_path))


if __name__ == "__main__":
	unittest.main()