
# Point d'entree de l'application FastAPI.
# Ce module cree l'application, initialise SQLite au demarrage et expose
# les routes publiques ainsi que le routeur principal de gestion des appels.
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.database.connection import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gere les ressources du cycle de vie de l'application.

    init_db est execute avant que le serveur commence a accepter les requetes.
    yield garde l'application active puis permet d'etendre ce bloc si besoin
    avec une phase d'arret propre.
    """

    # Cree la table calls si elle n'existe pas encore.
    init_db()
    yield


# Constructeur FastAPI : ces metadonnees alimentent notamment la documentation Swagger.
app = FastAPI(
    title="CallIQ API",
    description="AI-powered Call Intelligence Platform",
    version="0.3.0",
    lifespan=lifespan,
)

app.include_router(
    router,
    prefix="/api/v1",
    tags=["Call Analysis"],
)


@app.get("/")
def root():
    """Retourne un message de bienvenue et indique que l'application fonctionne."""
    return {
        "message": "Welcome to CallIQ API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    """Expose un controle leger permettant de verifier l'etat du service."""
    return {"status": "healthy"}
