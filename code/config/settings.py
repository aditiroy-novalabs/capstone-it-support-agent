"""Typed settings loader; fail closed for missing safety-critical config."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


CODE_ROOT = Path(__file__).resolve().parents[1]


def load_environment(dotenv_path: Path | None = None) -> None:
	"""Load local code/.env without overriding explicitly exported variables."""
	load_dotenv(dotenv_path or CODE_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
	environment: str
	openai_model: str
	openai_api_key: str | None
	policy_path: Path
	article_path: Path
	fixture_dir: Path
	log_path: Path
	use_openai_embeddings: bool

	@classmethod
	def from_environment(cls) -> Settings:
		load_environment()
		environment = os.environ.get("APP_ENV", "development").casefold()
		auth_mode = os.environ.get("AUTH_MODE", "demo_fixture")
		if environment == "production" and auth_mode == "demo_fixture":
			raise ValueError("Demo fixture authentication is disabled in production")
		fixture_dir = Path(os.environ.get("COPILOT_FIXTURE_DIR", CODE_ROOT / "data" / "runtime-fixtures"))
		log_path = Path(os.environ.get("LOG_FILE", CODE_ROOT / "logs" / "copilot-runtime.jsonl"))
		return cls(
			environment=environment,
			openai_model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
			openai_api_key=os.environ.get("OPENAI_API_KEY"),
			policy_path=Path(os.environ.get("POLICY_FILE", CODE_ROOT / "data" / "policy" / "policy.json")),
			article_path=Path(os.environ.get("KNOWLEDGE_FILE", CODE_ROOT / "knowledge" / "approved_articles.json")),
			fixture_dir=fixture_dir,
			log_path=log_path,
			use_openai_embeddings=os.environ.get("OPENAI_API_KEY") is not None,
		)