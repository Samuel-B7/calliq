
from elevenlabs import ElevenLabs

from app.config import settings


if not settings.elevenlabs_api_key:
    raise ValueError("ELEVENLABS_API_KEY is missing from .env")


client = ElevenLabs(
    api_key=settings.elevenlabs_api_key,
)

response = client.voices.search()

print("\n========== AVAILABLE VOICES ==========\n")

for voice in response.voices:
    print(f"Name: {voice.name}")
    print(f"Voice ID: {voice.voice_id}")
    print(f"Category: {voice.category}")
    print(f"Labels: {voice.labels}")
    print("-" * 40)
