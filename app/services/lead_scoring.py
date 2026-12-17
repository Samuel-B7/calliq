
# Calcul deterministe du score commercial d'un prospect.
# Cette logique ne repose pas sur Claude : elle applique des regles explicites
# a l'information structuree deja extraite du transcript.
from app.models.schemas import CallAnalysis, LeadScore


def calculate_lead_score(analysis: CallAnalysis) -> LeadScore:
    """
    Calcule un score commercial deterministe de 0 a 100.

    Chaque critere connu rapporte un nombre fixe de points. Le score final est
    obtenu par addition ; aucune valeur aleatoire ni appel a un modele n'est utilise.
    La categorie est ensuite derivee des seuils 40 et 70.
    """

    # breakdown conserve le detail des points par critere.
    # reasons conserve les explications affichees dans l'interface.
    breakdown = {}
    reasons = []

    # 1. Budget : un budget numerique strictement positif rapporte 20 points.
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
