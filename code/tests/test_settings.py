"""Tests for local environment loading."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config.settings import load_environment


class SettingsTests(unittest.TestCase):
	def test_load_environment_reads_dotenv_without_overriding_shell_values(self) -> None:
		with tempfile.TemporaryDirectory() as temporary_directory:
			dotenv_path = Path(temporary_directory) / ".env"
			dotenv_path.write_text("OPENAI_API_KEY=dummy-test-value\n", encoding="utf-8")
			with patch.dict(os.environ, {}, clear=True):
				load_environment(dotenv_path)
				self.assertEqual(os.environ["OPENAI_API_KEY"], "dummy-test-value")
				os.environ["OPENAI_API_KEY"] = "shell-value"
				load_environment(dotenv_path)
				self.assertEqual(os.environ["OPENAI_API_KEY"], "shell-value")


if __name__ == "__main__":
	unittest.main()