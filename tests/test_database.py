
# Tests d'integration du stockage SQLite avec une base temporaire par test.
# monkeypatch isole chaque scenario afin qu'aucune donnnee locale ne soit modifiee.
from app.database import connection
from app.database.connection import init_db
from app.database.repository import (
    save_call,
    get_call,
    list_calls,
)
from app.models.schemas import CallAnalysis, LeadScore


def test_save_and_retrieve_call(tmp_path, monkeypatch):
    """
    Verifie qu'un appel complete peut etre enregistre puis relu integralement.

    tmp_path fournit un dossier temporaire propre et monkeypatch redirige DB_PATH
    vers une base specifique a ce test.
    """
    # Le fichier test.db est cree uniquement dans le dossier temporaire du test.
    test_db = tmp_path / "test.db"
    monkeypatch.setattr(connection, "DB_PATH", test_db)

    init_db()

    analysis = CallAnalysis(
        language="French",
        summary="Looking for an apartment in Jerusalem.",
        intent="property_search",
        location="Jerusalem",
        property_type="Apartment",
        budget=2_000_000,
        currency="ILS",
        timeline="Two months",
        callback_requested=True,
        interest_level="high",
        lead_status="qualified",
        objections=[],
        next_action="Call the prospect.",
    )

    lead_score = LeadScore(
        score=100,
        category="high",
        breakdown={"budget": 20, "location": 15},
        reasons=["Budget and location are known."],
    )

    call_id = save_call(
        transcript="I am looking for an apartment.",
        analysis=analysis,
        lead_score=lead_score,
    )

    result = get_call(call_id)

    assert result is not None
    assert result["id"] == call_id
    assert result["analysis"]["intent"] == "property_search"
    assert result["lead_score"]["score"] == 100


def test_get_nonexistent_call(tmp_path, monkeypatch):
    """Verifie qu'une recherche d'identifiant absent retourne None."""
    monkeypatch.setattr(
        connection,
        "DB_PATH",
        tmp_path / "test.db",
    )

    init_db()

    result = get_call(999)

    assert result is None


def test_list_calls(tmp_path, monkeypatch):
    """
    Verifie que l'historique retourne tous les appels recents dans l'ordre inverse.

    L'ordre attendu place le dernier appel insere en premier, grace a ORDER BY id DESC.
    """
    monkeypatch.setattr(
        connection,
        "DB_PATH",
        tmp_path / "test.db",
    )

    init_db()

    analysis = CallAnalysis(
        language="French",
        summary="Apartment search.",
        intent="property_search",
        location="Jerusalem",
        property_type="Apartment",
        budget=2_000_000,
        currency="ILS",
        timeline="Two months",
        callback_requested=True,
        interest_level="high",
        lead_status="qualified",
        objections=[],
        next_action="Call back.",
    )

    lead_score = LeadScore(
        score=100,
        category="high",
        breakdown={},
        reasons=[],
    )

    save_call("Transcript 1", analysis, lead_score)
    save_call("Transcript 2", analysis, lead_score)

    results = list_calls()

    assert len(results) == 2
    assert results[0]["id"] > results[1]["id"]
