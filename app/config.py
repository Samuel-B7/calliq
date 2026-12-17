
# Chargement centralise de la configuration de l'application.
# Pydantic Settings permet de lire les valeurs depuis les variables d'environnement
# ou depuis un fichier .env tout en validant leurs types.
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Definit les parametres requis et optionnels de CallIQ.

    anthropic_api_key est obligatoire : l'application ne pourra pas demarrer
    si ANTHROPIC_API_KEY n'est pas fourni dans l'environnement ou dans .env.
    """

    # Pydantic Settings mappe automatiquement ce champ a ANTHROPIC_API_KEY.
    anthropic_api_key: str

    # Pydantic Settings mappe automatiquement ce champ a ELEVENLABS_API_KEY.
    elevenlabs_api_key: str | None = None

    # Cette valeur est utilisee par defaut pour choisir le modele Claude.
    anthropic_model: str = "claude-sonnet-5-5"

    # env_file charge les secrets locaux depuis .env.
    # utf-8 evite les problemes d'encodage des caracteres accentues.
    # extra="ignore" accepte des variables supplementaires sans les transformer en champs.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    


settings = Settings()
