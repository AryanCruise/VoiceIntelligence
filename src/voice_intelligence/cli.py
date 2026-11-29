"""CLI entry point for the Phase 1 voice loop (audio in -> English text -> echo reply -> TTS audio out)."""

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
    """Create CLI argument parser for the voice echo loop."""
    parser = argparse.ArgumentParser(
        prog="voice-intelligence-cli",
        description="Run the voice loop: audio in -> English text -> echo reply -> TTS audio out",
    )
    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        default=None,
        help="Path to input audio file (WAV/MP3/WebM). If omitted with --mock, synthetic WAV bytes are used.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Optional path to write the synthesized output WAV audio.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run with offline mocked Sarvam responses (zero API cost / no key needed).",
    )
    return parser


def execute_voice_cli(
    args_list: Sequence[str] | None = None,
    voice_client: SarvamVoiceClient | None = None,
) -> VoiceLoopResult:
    """Parse CLI arguments, execute the voice echo loop, write output audio, and print JSON summary."""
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
    """CLI entry point returning POSIX exit code."""
    try:
        execute_voice_cli()
        return 0
    except Exception as exc:  # pragma: no cover - top-level CLI guard
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
