import json
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError

import pytest

from bot.nlp_clients.base_nlp_client import (
    NLPAuthenticationError,
    NLPBadRequestError,
    NLPServiceError,
    NLPRateLimitError,
)
from src.datafusions.datafusion import DataFusion


def test_datafusion_sends_chat_history_and_returns_text():
    response = {"choices": [{"message": {"content": "  Katana online.  "}}]}
    fake_response = BytesIO(json.dumps(response).encode("utf-8"))

    with patch("src.datafusions.datafusion.urlopen", return_value=fake_response) as mocked:
        client = DataFusion(api_key="test-key", base_url="https://example.test/v1", model="test-model")
        result = client.get_response([{"role": "user", "content": "Hello"}])

    assert result == "Katana online."
    request = mocked.call_args.args[0]
    assert request.full_url == "https://example.test/v1/chat/completions"
    assert request.get_header("Authorization") == "Bearer test-key"
    assert json.loads(request.data) == {
        "model": "test-model",
        "messages": [{"role": "user", "content": "Hello"}],
    }


def test_datafusion_without_key_fails_only_when_inference_is_requested():
    with patch.dict("os.environ", {}, clear=True):
        client = DataFusion(api_key="")
        with pytest.raises(NLPAuthenticationError, match="not configured"):
            client.get_response([{"role": "user", "content": "Hello"}])


@pytest.mark.parametrize("history", [[], None, [{"role": "tool", "content": "bad"}], [{"role": "user"}]])
def test_datafusion_rejects_invalid_history(history):
    client = DataFusion(api_key="test-key")
    with pytest.raises(NLPBadRequestError):
        client.get_response(history)


def test_datafusion_maps_rate_limit_without_leaking_provider_body():
    error = HTTPError(
        "https://example.test/v1/chat/completions",
        429,
        "rate limited",
        {},
        BytesIO(b"private provider response"),
    )
    client = DataFusion(api_key="test-key", base_url="https://example.test/v1")

    with patch("src.datafusions.datafusion.urlopen", side_effect=error):
        with pytest.raises(NLPRateLimitError, match="HTTP 429"):
            client.get_response([{"role": "user", "content": "Hello"}])


def test_datafusion_maps_network_errors():
    client = DataFusion(api_key="test-key")
    with patch("src.datafusions.datafusion.urlopen", side_effect=OSError("offline")):
        with pytest.raises(NLPServiceError, match="Could not reach"):
            client.get_response([{"role": "user", "content": "Hello"}])
