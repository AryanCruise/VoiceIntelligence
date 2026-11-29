import base64
import os
from pathlib import Path

from dotenv import load_dotenv
from sarvamai import SarvamAI


def main() -> None:
    load_dotenv()
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY is not set in environment or .env")

    client = SarvamAI(api_subscription_key=api_key)

    tts_response = client.text_to_speech.convert(
        text="नमस्ते, कार्बन मोनोऑक्साइड की सुरक्षित सीमा 50 ppm है।",
        language_code="hi-IN",
        model="bulbul:v3",
        speaker="shubh",
    )
    wav_bytes = base64.b64decode(tts_response.audios[0])
    out_path = Path("sarvam_output.wav")
    out_path.write_bytes(wav_bytes)
    print(f"TTS success: saved {len(wav_bytes)} bytes to {out_path}")

    stt_response = client.speech_to_text.transcribe(
        file=("sarvam_output.wav", wav_bytes, "audio/wav"),
        model="saaras:v3",
        mode="translate",
    )
    print(f"STT (saaras:v3 translate) language: {stt_response.language_code}")
    print(f"STT (saaras:v3 translate) transcript: {stt_response.transcript}")

    chat_response = client.chat.completions(
        model="sarvam-105b",
        messages=[
            {
                "role": "system",
                "content": "You are a plant safety assistant. Answer in one short sentence.",
            },
            {
                "role": "user",
                "content": f"Confirm this rule from QSHE-H-C&I-G-01: {stt_response.transcript}",
            },
        ],
    )
    print(f"Chat (sarvam-105b) reply: {chat_response.choices[0].message.content}")


if __name__ == "__main__":
    main()
