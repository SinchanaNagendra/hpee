"""Tests for the LLM abstraction layer (US-001)."""

import time
from unittest.mock import MagicMock, patch

import pytest

from orchestrator.exceptions import (
    ConfigurationError,
    LLMBudgetExceeded,
    LLMError,
)
from orchestrator.llm.cost_tracker import CostTracker, PRICING_TABLE
from orchestrator.llm.factory import create_llm_client


# ===================================================================
# OpenAIClient tests
# ===================================================================


class TestOpenAIClient:
    def test_init_missing_api_key(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "")
        from orchestrator.llm.openai_client import OpenAIClient

        with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
            OpenAIClient()

    def test_init_success(self, mock_openai_env):
        with patch("orchestrator.llm.openai_client.OpenAI"):
            from orchestrator.llm.openai_client import OpenAIClient

            client = OpenAIClient()
            assert client._provider_name == "openai"
            assert client.model == "test-gpt-model"

    def test_generate_success(self, mock_openai_env):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"result": "hello"}'
        mock_response.usage.prompt_tokens = 50
        mock_response.usage.completion_tokens = 10

        with patch("orchestrator.llm.openai_client.OpenAI") as MockOpenAI:
            MockOpenAI.return_value.chat.completions.create.return_value = mock_response
            from orchestrator.llm.openai_client import OpenAIClient

            client = OpenAIClient()
            result = client.generate("system", "user")
            assert '"result": "hello"' in result

    def test_generate_with_schema(self, mock_openai_env):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"files": []}'
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 20

        with patch("orchestrator.llm.openai_client.OpenAI") as MockOpenAI:
            mock_create = MockOpenAI.return_value.chat.completions.create
            mock_create.return_value = mock_response
            from orchestrator.llm.openai_client import OpenAIClient

            client = OpenAIClient()
            result = client.generate("sys", "usr", response_schema={"type": "object"})
            call_kwargs = mock_create.call_args[1]
            assert call_kwargs["response_format"] == {"type": "json_object"}
            assert "max_tokens" in call_kwargs

    def test_rate_limit_retry(self, mock_openai_env):
        from openai import RateLimitError

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "ok"
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5

        with patch("orchestrator.llm.openai_client.OpenAI") as MockOpenAI, \
             patch("orchestrator.llm.openai_client.time.sleep") as mock_sleep:
            mock_create = MockOpenAI.return_value.chat.completions.create
            mock_create.side_effect = [RateLimitError("limit", response=MagicMock(), body=None), mock_response]
            from orchestrator.llm.openai_client import OpenAIClient

            client = OpenAIClient()
            result = client.generate("sys", "usr", max_retries=3)
            assert result == "ok"
            mock_sleep.assert_called_once()

    def test_max_retries_exhausted(self, mock_openai_env):
        from openai import RateLimitError

        with patch("orchestrator.llm.openai_client.OpenAI") as MockOpenAI, \
             patch("orchestrator.llm.openai_client.time.sleep"):
            mock_create = MockOpenAI.return_value.chat.completions.create
            mock_create.side_effect = RateLimitError("limit", response=MagicMock(), body=None)
            from orchestrator.llm.openai_client import OpenAIClient

            client = OpenAIClient()
            with pytest.raises(LLMError, match="Max retries"):
                client.generate("sys", "usr", max_retries=2)

    def test_api_error_raised(self, mock_openai_env):
        from openai import APIError

        with patch("orchestrator.llm.openai_client.OpenAI") as MockOpenAI:
            mock_create = MockOpenAI.return_value.chat.completions.create
            mock_create.side_effect = APIError("fail", request=MagicMock(), body=None)
            from orchestrator.llm.openai_client import OpenAIClient

            client = OpenAIClient()
            with pytest.raises(LLMError, match="API Error"):
                client.generate("sys", "usr")

    def test_sanitize_control_chars(self, mock_openai_env):
        from orchestrator.llm.openai_client import OpenAIClient

        assert OpenAIClient._sanitize("hello<ctrl1>world") == "helloworld"
        assert OpenAIClient._sanitize("clean") == "clean"

    def test_reports_usage_to_cost_tracker(self, mock_openai_env, cost_tracker):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "ok"
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50

        with patch("orchestrator.llm.openai_client.OpenAI") as MockOpenAI:
            MockOpenAI.return_value.chat.completions.create.return_value = mock_response
            from orchestrator.llm.openai_client import OpenAIClient

            client = OpenAIClient()
            client.set_cost_tracker(cost_tracker)
            client.generate("sys", "usr")

            summary = cost_tracker.get_summary()
            assert summary["calls"] == 1
            assert summary["total_prompt_tokens"] == 100
            assert summary["total_completion_tokens"] == 50


# ===================================================================
# CostTracker tests
# ===================================================================


class TestCostTracker:
    def test_record_single_call(self, cost_tracker):
        cost_tracker.record("gpt-4o-mini", "openai", 100, 50)
        summary = cost_tracker.get_summary()
        assert summary["calls"] == 1
        assert summary["total_prompt_tokens"] == 100
        assert summary["total_completion_tokens"] == 50
        assert summary["total_tokens"] == 150

    def test_record_accumulates(self, cost_tracker):
        cost_tracker.record("gpt-4o-mini", "openai", 100, 50)
        cost_tracker.record("gemini-2.5-flash", "gemini", 200, 80)
        summary = cost_tracker.get_summary()
        assert summary["calls"] == 2
        assert summary["total_prompt_tokens"] == 300
        assert summary["total_completion_tokens"] == 130

    def test_cost_calculation(self, cost_tracker):
        cost_tracker.record("gpt-4o-mini", "openai", 1000, 1000)
        summary = cost_tracker.get_summary()
        expected = (1000 / 1000 * 0.00015) + (1000 / 1000 * 0.0006)
        assert abs(summary["total_cost_usd"] - expected) < 1e-10

    def test_unknown_model_zero_cost(self, cost_tracker):
        cost_tracker.record("unknown-model", "unknown", 1000, 1000)
        summary = cost_tracker.get_summary()
        assert summary["total_cost_usd"] == 0.0

    def test_budget_exceeded(self):
        tracker = CostTracker(budget_limit_usd=0.00001)
        with pytest.raises(LLMBudgetExceeded, match="Budget exceeded"):
            tracker.record("gpt-4o", "openai", 10000, 10000)

    def test_get_summary_format(self, cost_tracker):
        cost_tracker.record("gpt-4o-mini", "openai", 100, 50)
        summary = cost_tracker.get_summary()
        assert "total_cost_usd" in summary
        assert "total_tokens" in summary
        assert "calls" in summary
        assert "by_model" in summary
        assert "gpt-4o-mini" in summary["by_model"]
        assert summary["by_model"]["gpt-4o-mini"]["calls"] == 1

    def test_reset_clears_records(self, cost_tracker):
        cost_tracker.record("gpt-4o-mini", "openai", 100, 50)
        cost_tracker.reset()
        summary = cost_tracker.get_summary()
        assert summary["calls"] == 0
        assert summary["total_cost_usd"] == 0.0
        assert summary["total_prompt_tokens"] == 0

    def test_no_budget_when_zero(self):
        tracker = CostTracker(budget_limit_usd=0)
        tracker.record("gpt-4o", "openai", 10000, 10000)  # Should not raise


# ===================================================================
# ClientFactory tests
# ===================================================================


class TestClientFactory:
    def test_create_gemini_client(self, mock_env):
        with patch("orchestrator.llm.factory.GeminiClient") as MockGemini:
            instance = MagicMock()
            MockGemini.return_value = instance
            client = create_llm_client("gemini")
            assert client is instance
            MockGemini.assert_called_once()

    def test_create_openai_client(self, mock_openai_env):
        with patch("orchestrator.llm.factory.OpenAIClient") as MockOpenAI:
            instance = MagicMock()
            MockOpenAI.return_value = instance
            client = create_llm_client("openai")
            assert client is instance
            MockOpenAI.assert_called_once()

    def test_unknown_provider_raises(self):
        with pytest.raises(ConfigurationError, match="Unknown LLM provider"):
            create_llm_client("claude")

    def test_default_provider_is_gemini(self, mock_env):
        with patch("orchestrator.llm.factory.GeminiClient") as MockGemini:
            MockGemini.return_value = MagicMock()
            create_llm_client()
            MockGemini.assert_called_once()

    def test_cost_tracker_attached(self, mock_env, cost_tracker):
        with patch("orchestrator.llm.factory.GeminiClient") as MockGemini:
            instance = MagicMock()
            MockGemini.return_value = instance
            create_llm_client("gemini", cost_tracker=cost_tracker)
            instance.set_cost_tracker.assert_called_once_with(cost_tracker)

    def test_case_insensitive_provider(self, mock_openai_env):
        with patch("orchestrator.llm.factory.OpenAIClient") as MockOpenAI:
            MockOpenAI.return_value = MagicMock()
            create_llm_client("OpenAI")
            MockOpenAI.assert_called_once()


# ===================================================================
# GeminiClient enhancement tests
# ===================================================================


class TestGeminiClientEnhancements:
    def test_reports_usage(self, mock_env, cost_tracker):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "result"
        mock_response.usage.prompt_tokens = 80
        mock_response.usage.completion_tokens = 40

        with patch("orchestrator.llm.gemini_client.OpenAI") as MockOpenAI:
            MockOpenAI.return_value.chat.completions.create.return_value = mock_response
            from orchestrator.llm.gemini_client import GeminiClient

            client = GeminiClient()
            client.set_cost_tracker(cost_tracker)
            client.generate("sys", "usr")

            summary = cost_tracker.get_summary()
            assert summary["calls"] == 1
            assert summary["total_prompt_tokens"] == 80

    def test_transient_error_retry(self, mock_env):
        from openai import APITimeoutError

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "ok"
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5

        with patch("orchestrator.llm.gemini_client.OpenAI") as MockOpenAI, \
             patch("orchestrator.llm.gemini_client.time.sleep"):
            mock_create = MockOpenAI.return_value.chat.completions.create
            mock_create.side_effect = [
                APITimeoutError(request=MagicMock()),
                mock_response,
            ]
            from orchestrator.llm.gemini_client import GeminiClient

            client = GeminiClient()
            result = client.generate("sys", "usr", max_retries=3)
            assert result == "ok"

    def test_provider_name_set(self, mock_env):
        with patch("orchestrator.llm.gemini_client.OpenAI"):
            from orchestrator.llm.gemini_client import GeminiClient

            client = GeminiClient()
            assert client._provider_name == "gemini"
