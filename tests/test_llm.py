import json

import httpx
import pytest

from voice_intelligence.config import Settings
from voice_intelligence.llm import ConfigurableLLMClient, LLMError, extract_json_object


def test_extract_json_object_handles_markdown_fences_and_surrounding_text() -> None:
    raw = 'Here is the JSON:\n```json\n{"found": true, "answer_en": "50 ppm TWA"}\n```'
    parsed = extract_json_object(raw)
    assert parsed["found"] is True
    assert parsed["answer_en"] == "50 ppm TWA"

    with pytest.raises(LLMError):
        extract_json_object("No JSON object here")


def test_configurable_llm_client_sarvam_and_openai_via_mock_transport() -> None:
    def sarvam_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["api-subscription-key"] == "sarvam_test_key"
        body = json.loads(request.content.decode("utf-8"))
        assert body["model"] == "sarvam-105b-conversations"
        assert body["max_tokens"] == 1024
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '{"found": true, "answer_en": "CO limit is 50 ppm TWA."}'
                        }
                    }
                ]
            },
        )

    sarvam_client = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="sarvam", sarvam_api_key="sarvam_test_key"),
        http_client=httpx.Client(transport=httpx.MockTransport(sarvam_handler)),
    )
    out = sarvam_client.generate_json("sys", "user", tier="fast")
    assert out["found"] is True
    assert out["answer_en"] == "CO limit is 50 ppm TWA."

    def openai_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer sk-openai-test"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '{"found": false, "answer_en": "Not found in documents, ask your supervisor."}'
                        }
                    }
                ]
            },
        )

    openai_client = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="openai", openai_api_key="sk-openai-test"),
        http_client=httpx.Client(transport=httpx.MockTransport(openai_handler)),
    )
    out_openai = openai_client.generate_json("sys", "user", tier="reasoner")
    assert out_openai["found"] is False
