"""Tests for configuring OpenAI-compatible chat and embedding endpoints."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from agent.core_agent import ChatModel
from tool_retrieval.embedder import embed_documents, embed_query


class OpenAIEndpointTests(unittest.TestCase):
	def test_chat_model_uses_configured_base_url(self) -> None:
		base_url = "https://openai.vocareum.com/v1"
		with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_BASE_URL": base_url}):
			with patch("agent.core_agent.ChatOpenAI") as chat_client:
				ChatModel()

		chat_client.assert_called_once_with(
			model="gpt-4o-mini",
			api_key="test-key",
			base_url=base_url,
			temperature=0,
			timeout=30,
			max_retries=1,
		)

	def test_embedding_clients_use_configured_base_url_and_model(self) -> None:
		base_url = "https://openai.vocareum.com/v1"
		environment = {
			"OPENAI_API_KEY": "test-key",
			"OPENAI_BASE_URL": base_url,
			"OPENAI_EMBEDDING_MODEL": "embedding-model",
		}
		with patch.dict(os.environ, environment):
			with patch("langchain_openai.OpenAIEmbeddings") as embedding_client:
				instance = embedding_client.return_value
				instance.embed_documents.return_value = [[0.1, 0.2]]
				instance.embed_query.return_value = [0.3, 0.4]
				documents = embed_documents(["sample"], backend="openai")
				query = embed_query("sample", backend="openai")

		self.assertEqual(documents.shape, (1, 2))
		self.assertEqual(query.shape, (1, 2))
		self.assertEqual(embedding_client.call_count, 2)
		for call in embedding_client.call_args_list:
			self.assertEqual(call.kwargs["base_url"], base_url)
			self.assertEqual(call.kwargs["model"], "embedding-model")


if __name__ == "__main__":
	unittest.main()