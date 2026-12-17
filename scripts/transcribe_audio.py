
from pathlib import Path

from elevenlabs import ElevenLabs

from app.config import settings


AUDIO_DIR = Path("data/audio")

AUDIO_FILES = [
    "prospect_001_bella.mp3",
    "prospect_002_roger.mp3",
]

MODEL_ID = "scribe_v3"


def transcribe_audio(client: ElevenLabs, filename: str) -> str:
    audio_path = AUDIO_DIR / filename

    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    print(f"\nTranscribing: {filename}")

    with audio_path.open("rb") as audio_file:
        transcription = client.speech_to_text.convert(
            file=audio_file,
            model_id=MODEL_ID,
            language_code="fra",
            diarize=False,
            tag_audio_events=False,
        )

    text = transcription.text

    print("\n========== TRANSCRIPTION ==========")
    print(text)
    print("=" * 36)

    return text


def main() -> None:
    if not settings.elevenlabs_api_key:
        raise ValueError("ELEVENLABS_API_KEY is missing from .env")

    client = ElevenLabs(
        api_key=settings.elevenlabs_api_key
    )

    for filename in AUDIO_FILES:
        transcribe_audio(client, filename)


if __name__ == "__main__":
    main()
