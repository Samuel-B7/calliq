
from app.models.schemas import CallAnalysis
from app.services.lead_scoring import calculate_lead_score


def make_analysis(**overrides):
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
    analysis = make_analysis()

    result = calculate_lead_score(analysis)

    assert result.score == 100
    assert result.category == "high"


def test_lead_without_information():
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
