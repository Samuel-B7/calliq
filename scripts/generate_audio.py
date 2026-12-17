
from pathlib import Path

from elevenlabs import ElevenLabs

from app.config import settings


# Configuration des voix
VOICES = {
    "bella": "hpp4J3VqNfWAUOO0d1Us",
    "roger": "CwhRBWXzGAHq8TQ4Fs17",
}

MODEL_ID = "eleven_multilingual_v2"

OUTPUT_DIR = Path("data/audio")


# Deux messages fictifs de prospects
SAMPLES = [
    {
        "filename": "prospect_001_bella.mp3",
        "voice": "bella",
        "text": (
            "Bonjour, je vous appelle parce que j'ai vu votre annonce "
            "pour un appartement à Jérusalem. Je voulais savoir s'il "
            "était toujours disponible et si on pouvait organiser une visite. "
            "Vous pouvez me rappeler quand vous avez un moment. Merci, au revoir."
        ),
    },
    {
        "filename": "prospect_002_roger.mp3",
        "voice": "roger",
        "text": (
            "Bonjour, je cherche un appartement de quatre pièces "
            "à Beit Shemesh. Mon budget est d'environ un million "
            "huit cent mille shekels. J'aimerais déménager dans les "
            "trois prochains mois. Est-ce que vous avez des biens "
            "qui pourraient correspondre ? Merci de me rappeler."
        ),
    },
]


def generate_audio(client: ElevenLabs, sample: dict) -> None:
    voice_id = VOICES[sample["voice"]]
    output_path = OUTPUT_DIR / sample["filename"]

    audio = client.text_to_speech.convert(
        text=sample["text"],
        voice_id=voice_id,
        model_id=MODEL_ID,
        output_format="mp3_44100_128",
    )

    with output_path.open("wb") as audio_file:
        for chunk in audio:
            audio_file.write(chunk)

    print(f"Audio generated: {output_path}")


def main() -> None:
    if not settings.elevenlabs_api_key:
        raise ValueError("ELEVENLABS_API_KEY is missing from .env")

    client = ElevenLabs(
        api_key=settings.elevenlabs_api_key
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for sample in SAMPLES:
        generate_audio(client, sample)

    print("\nAll audio files generated successfully!")


if __name__ == "__main__":
    main()
