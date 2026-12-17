
# Tests unitaires des regles deterministes de calcul du score commercial.
# Ces tests couvrent les cas complet, vide et partiellement renseigne.
from app.models.schemas import CallAnalysis
from app.services.lead_scoring import calculate_lead_score


def make_analysis(**overrides):
    """
    Construit une analyse valide avec des valeurs par defaut realistes.

    overrides remplace selectivement les champs de test afin d'obtenir rapidement
    les scenarios particulierement recherches.
    """
    data = {
        "language": "français",
        "summary": "Test conversation",
        "intent": "property_search",
        "location": "Jérusalem",
        "property_type": "Appartement",
        "budget": 2000000,
        "currency": "ILS",
        "timeline": "Dans deux mois",
        "callback_requested": True,
        "interest_level": "high",
        "lead_status": "qualified",
        "objections": [],
        "next_action": "Rappeler le prospect.",
    }

    data.update(overrides)
    return CallAnalysis(**data)


def test_high_quality_lead():
    """Verifie qu'une analyse complete atteint 100 points et la categorie high."""
    analysis = make_analysis()

    result = calculate_lead_score(analysis)

    assert result.score == 100
    assert result.category == "high"


def test_lead_without_information():
    """Verifie qu'une analyse sans information utile reste a 0 point."""
    analysis = make_analysis(
        intent="other",
        location=None,
        property_type=None,
        budget=None,
        timeline=None,
        callback_requested=False,
    )

    result = calculate_lead_score(analysis)

    assert result.score == 0
    assert result.category == "low"


def test_partial_lead():
    """Verifie qu'une recherche explicite seule rapporte 20 points."""
    analysis = make_analysis(
        location=None,
        property_type=None,
        budget=None,
        timeline=None,
        callback_requested=False,
    )

    result = calculate_lead_score(analysis)

    assert result.score == 20
    assert result.category == "low"
