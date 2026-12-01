"""LangChain/OpenAI model adapter shared by bounded specialist agents."""

from __future__ import annotations

import os
from time import perf_counter

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config.settings import load_environment
from monitoring.logging_config import log_event


class ModelUnavailableError(RuntimeError):
	"""Raised when an LLM-backed response is requested without configuration."""


class ChatModel:
	"""Create a role-scoped LangChain chain; never bind tools to the model."""

	def __init__(self) -> None:
		load_environment()
		api_key = os.environ.get("OPENAI_API_KEY")
		if not api_key:
			raise ModelUnavailableError("OPENAI_API_KEY is not configured")
		self._model = ChatOpenAI(
			model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
			api_key=api_key,
			base_url=os.environ.get("OPENAI_BASE_URL") or None,
			temperature=0,
			timeout=30,
			max_retries=1,
		)

	def invoke(self, system_prompt: str, user_prompt: str, stage: str | None = None) -> str:
		"""Call the model, logging latency and failures; callers decide how to fall back."""
		chain = ChatPromptTemplate.from_messages(
			[("system", "{system}"), ("human", "{input}")]
		) | self._model | StrOutputParser()
		started = perf_counter()
		try:
			result = chain.invoke({"system": system_prompt, "input": user_prompt})
		except Exception as error:
			outcome = "timeout" if "timeout" in type(error).__name__.casefold() else "failed"
			log_event("dependency_failed", "agent", outcome, "model_unavailable", int((perf_counter() - started) * 1000), stage)
			raise
		log_event("model_completed", "agent", "success", None, int((perf_counter() - started) * 1000), stage)
		return result