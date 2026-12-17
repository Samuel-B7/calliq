
from typing import BinaryIO

from elevenlabs import ElevenLabs

from app.config import settings


MODEL_ID = "scribe_v3"


def transcribe_audio(audio_file: BinaryIO) -> str:
    if not settings.elevenlabs_api_key:
        raise ValueError("ELEVENLABS_API_KEY is missing from .env")

    client = ElevenLabs(
        api_key=settings.elevenlabs_api_key
    )

    transcription = client.speech_to_text.convert(
        file=audio_file,
        model_id=MODEL_ID,
        language_code="fra",
        diarize=False,
        tag_audio_events=False,
    )

    return transcription.text.strip()
