from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path
from typing import Sequence

from voice_intelligence.config import get_settings
from voice_intelligence.logging_utils import configure_logging
from voice_intelligence.voice import (
    SarvamVoiceClient,
    VoiceLoopResult,
    generate_silent_wav_bytes,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="voice-intelligence-cli")
    parser.add_argument("--input", "-i", type=Path, default=None)
    parser.add_argument("--output", "-o", type=Path, default=None)
    parser.add_argument("--mock", action="store_true")
    return parser


def execute_voice_cli(
    args_list: Sequence[str] | None = None,
    voice_client: SarvamVoiceClient | None = None,
) -> VoiceLoopResult:
    parser = build_parser()
    args = parser.parse_args(args_list)

    settings = get_settings()
    configure_logging(settings.log_level)

    if args.input is not None:
        if not args.input.exists():
            raise FileNotFoundError(f"Input audio file not found: {args.input}")
        audio_bytes = args.input.read_bytes()
        filename = args.input.name
    elif args.mock or voice_client is not None:
        audio_bytes = generate_silent_wav_bytes(duration_ms=200)
        filename = "synthetic_input.wav"
    else:
        raise ValueError("Please provide --input <audio_file> or pass --mock for offline testing.")

    client = voice_client or SarvamVoiceClient(settings=settings, mock_mode=args.mock)
    result = client.run_echo_voice_loop(audio_bytes=audio_bytes, filename=filename)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(base64.b64decode(result.audio_base64))

    summary = {
        "transcript_en": result.transcript_en,
        "detected_language_code": result.detected_language_code,
        "reply_text": result.reply_text,
        "audio_bytes_len": len(base64.b64decode(result.audio_base64)),
        "output_file": str(args.output) if args.output else None,
        "timings_ms": result.timings_ms,
    }
    print(json.dumps(summary, indent=2))
    return result


def main() -> int:
    try:
        execute_voice_cli()
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
