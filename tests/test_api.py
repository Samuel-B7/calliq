
# Tests d'integration des endpoints racine, sante et validation de l'API.
# TestClient simule les appels HTTP sans lancer un serveur reseau externe.
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_endpoint():
    """Verifie que l'endpoint racine confirme que CallIQ est actif."""
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():
    """Verifie que l'endpoint de sante retourne son statut attendu."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_analyze_rejects_empty_transcript():
    """
    Verifie qu'un transcript compose uniquement d'espaces est rejete.

    Le code 422 est celui attendu pour une erreur de validation Pydantic.
    """
    with TestClient(app) as client:    
        response = client.post(
            "/api/v1/analyze",
            json={"transcript": "   "},
        )

    assert response.status_code == 422
