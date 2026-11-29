import json

import httpx

from voice_intelligence.config import Settings
from voice_intelligence.translate import (
    SarvamTranslator,
    detect_language_code,
    protect_glossary_terms,
    restore_glossary_terms,
)


def test_detect_language_code_supports_indic_scripts_and_codemixed_text() -> None:
    assert detect_language_code("कार्बन मोनोऑक्साइड की सीमा क्या है?") == "hi-IN"
    assert detect_language_code("गॅस गळतीची मर्यादा काय आहे?") == "mr-IN"
    assert detect_language_code("கார்பன் மோனாக்சைடு அளவு என்ன?") == "ta-IN"
    assert detect_language_code("CO limit kitna hona chahiye?") == "hi-IN"
    assert detect_language_code("Pressure transmitter limit kay aahe?") == "mr-IN"
    assert detect_language_code("What is the safe CO limit in ppm?") == "en-IN"
    assert detect_language_code("Any text", preferred_language_code="ta-IN") == "ta-IN"


def test_glossary_protection_preserves_codes_numbers_units_and_instruments() -> None:
    sample = (
        "According to QSHE-H-C&I-G-01 (Section 5.0), CO concentration on a Pressure Transmitter "
        "must be less than 50 ppm TWA for 15 minutes under SG-21 and RAL - 4."
    )
    protection = protect_glossary_terms(sample)

    assert "QSHE-H-C&I-G-01" in protection.protected_terms
    assert "50 ppm" in protection.protected_terms
    assert "15 minutes" in protection.protected_terms
    assert "SG-21" in protection.protected_terms
    assert "RAL - 4" in protection.protected_terms
    assert any(t.lower() == "pressure transmitter" for t in protection.protected_terms)

    simulated_hi = protection.masked_text.replace("According to", "के अनुसार").replace("must be less than", "से कम होना चाहिए")
    restored = restore_glossary_terms(simulated_hi, protection)

    assert "QSHE-H-C&I-G-01" in restored
    assert "50 ppm" in restored
    assert "15 minutes" in restored
    assert "SG-21" in restored
    assert "RAL - 4" in restored
    assert "Pressure Transmitter" in restored
    assert "GLOSS_" not in restored


def test_sarvam_translator_calls_translate_endpoint_and_restores_protected_terms() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://api.sarvam.ai/translate")
        assert request.headers["api-subscription-key"] == "test_sarvam_key"
        body = json.loads(request.content.decode("utf-8"))
        assert body["source_language_code"] == "en-IN"
        assert body["target_language_code"] == "hi-IN"
        assert body["model"] == "mayura:v1"
        assert body["numerals_format"] == "international"
        masked_input = body["input"]
        assert "GLOSS_0_END" in masked_input
        return httpx.Response(
            200,
            json={
                "request_id": "req_tr_501",
                "translated_text": f"के अनुसार {masked_input}",
                "source_language_code": "en-IN",
            },
        )

    settings = Settings(_env_file=None, sarvam_api_key="test_sarvam_key")
    translator = SarvamTranslator(
        settings=settings,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    res = translator.translate_answer(
        "In QSHE-H-C&I-G-01, CO limit is 50 ppm for 15 minutes under SG-21.",
        target_language_code="hi-IN",
    )
    assert res.target_language_code == "hi-IN"
    assert "QSHE-H-C&I-G-01" in res.translated_text
    assert "50 ppm" in res.translated_text
    assert "15 minutes" in res.translated_text
    assert "SG-21" in res.translated_text
    assert "GLOSS_" not in res.translated_text
