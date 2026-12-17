
from app.models.schemas import CallAnalysis, LeadScore


def calculate_lead_score(analysis: CallAnalysis) -> LeadScore:
    """
    Calculate a deterministic commercial qualification score.

    The score is based on predefined business rules,
    not on an LLM-generated score.
    """

    breakdown = {}
    reasons = []

    # 1. Budget
    if analysis.budget is not None and analysis.budget > 0:
        breakdown["budget"] = 20
        reasons.append("A budget has been clearly identified.")
    else:
        breakdown["budget"] = 0

    # 2. Location
    if analysis.location and analysis.location.strip():
        breakdown["location"] = 15
        reasons.append("The desired location is known.")
    else:
        breakdown["location"] = 0

    # 3. Property type
    if analysis.property_type and analysis.property_type.strip():
        breakdown["property_type"] = 15
        reasons.append("The desired property type is known.")
    else:
        breakdown["property_type"] = 0

    # 4. Timeline
    if analysis.timeline and analysis.timeline.strip():
        breakdown["timeline"] = 20
        reasons.append("The prospect has specified a timeline.")
    else:
        breakdown["timeline"] = 0

    # 5. Explicit property search
    if analysis.intent == "property_search":
        breakdown["intent"] = 20
        reasons.append("The prospect has an explicit property search intent.")
    else:
        breakdown["intent"] = 0

    # 6. Callback request
    if analysis.callback_requested:
        breakdown["callback"] = 10
        reasons.append("The prospect explicitly requested a callback.")
    else:
        breakdown["callback"] = 0

    score = sum(breakdown.values())

    if score >= 70:
        category = "high"
    elif score >= 40:
        category = "medium"
    else:
        category = "low"

    return LeadScore(
        score=score,
        category=category,
        breakdown=breakdown,
        reasons=reasons,
    )
