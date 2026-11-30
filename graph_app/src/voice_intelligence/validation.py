from __future__ import annotations

import re
from pathlib import Path

from voice_intelligence.translate import SUPPORTED_INDIC_LANGUAGES

MAX_QUESTION_LENGTH = 1000
MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_IMAGE_BYTES = 10 * 1024 * 1024

ALLOWED_AUDIO_EXTENSIONS = frozenset(
    {".wav", ".mp3", ".webm", ".ogg", ".m4a", ".flac", ".aac", ".opus"}
)

ALLOWED_IMAGE_EXTENSIONS = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
)

ALLOWED_IMAGE_CONTENT_TYPES = frozenset(
    {
        "image/png",
        "image/jpeg",
        "image/jpg",
        "image/webp",
        "image/bmp",
        "image/gif",
        "application/octet-stream",
    }
)

ALLOWED_AUDIO_CONTENT_TYPES = frozenset(
    {
        "audio/wav",
        "audio/x-wav",
        "audio/wave",
        "audio/mpeg",
        "audio/mp3",
        "audio/webm",
        "audio/ogg",
        "audio/mp4",
        "audio/x-m4a",
        "audio/flac",
        "audio/aac",
        "audio/opus",
        "application/octet-stream",
    }
)

_ALLOWED_LANG_PREFIXES = frozenset(
    {"en", "hi", "mr", "ta", "te", "kn", "ml", "bn", "gu", "pa", "od", "or"}
)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def validate_language_code_input(language_code: str | None) -> str | None:
    if language_code is None:
        return None
    cleaned = language_code.strip()
    if not cleaned:
        return None

    for code in SUPPORTED_INDIC_LANGUAGES:
        if code.lower() == cleaned.lower():
            return code

    prefix = cleaned.split("-")[0].lower()
    if prefix in _ALLOWED_LANG_PREFIXES and len(cleaned) <= 8:
        return cleaned

    raise ValueError(
        f"Unsupported language_code '{language_code}'. Supported codes: {sorted(SUPPORTED_INDIC_LANGUAGES)}"
    )


def validate_question_input(
    question: str,
    language_code: str | None = None,
) -> tuple[str, str | None]:
    sanitized = _CONTROL_CHARS_RE.sub("", question).strip()
    if not sanitized:
        raise ValueError("Question cannot be empty.")
    if len(sanitized) > MAX_QUESTION_LENGTH:
        raise ValueError(
            f"Question length ({len(sanitized)}) exceeds maximum allowed {MAX_QUESTION_LENGTH} characters."
        )
    validated_lang = validate_language_code_input(language_code)
    return sanitized, validated_lang


def validate_audio_upload(
    audio_bytes: bytes,
    filename: str | None = None,
    content_type: str | None = None,
    language_code: str | None = None,
) -> None:
    if not audio_bytes:
        raise ValueError("Uploaded audio file is empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise ValueError(
            f"Uploaded audio file size ({len(audio_bytes)} bytes) exceeds 10 MB limit."
        )

    validate_language_code_input(language_code)

    ext = Path(filename or "").suffix.lower()
    base_ct = (content_type or "").split(";")[0].strip().lower()

    ext_ok = not ext or ext in ALLOWED_AUDIO_EXTENSIONS
    ct_ok = not base_ct or base_ct in ALLOWED_AUDIO_CONTENT_TYPES or base_ct.startswith("audio/")

    if not ext_ok and not (base_ct.startswith("audio/") and base_ct in ALLOWED_AUDIO_CONTENT_TYPES):
        raise ValueError(
            f"Unsupported audio file format (filename='{filename}', content_type='{content_type}')."
        )
    if not ct_ok:
        raise ValueError(
            f"Unsupported audio content-type '{content_type}'."
        )


def validate_image_upload(
    image_bytes: bytes,
    filename: str | None = None,
    content_type: str | None = None,
) -> None:
    if not image_bytes:
        raise ValueError("Uploaded image file is empty.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError(
            f"Uploaded image file size ({len(image_bytes)} bytes) exceeds 10 MB limit."
        )

    ext = Path(filename or "").suffix.lower()
    base_ct = (content_type or "").split(";")[0].strip().lower()

    ext_ok = not ext or ext in ALLOWED_IMAGE_EXTENSIONS
    ct_ok = not base_ct or base_ct in ALLOWED_IMAGE_CONTENT_TYPES or base_ct.startswith("image/")

    if not ext_ok and not (base_ct.startswith("image/") and base_ct in ALLOWED_IMAGE_CONTENT_TYPES):
        raise ValueError(
            f"Unsupported image file format (filename='{filename}', content_type='{content_type}')."
        )
    if not ct_ok:
        raise ValueError(
            f"Unsupported image content-type '{content_type}'."
        )
