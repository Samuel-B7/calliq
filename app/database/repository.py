
# Acces aux enregistrements d'appels dans SQLite.
# Ce module convertit les objets Pydantic en JSON pour les stocker,
# puis reconvertit les donnees JSON en dictionnaires exploites par l'API.
import json
from datetime import datetime, timezone

from app.database.connection import get_connection
from app.models.schemas import CallAnalysis, LeadScore


def save_call(
    transcript: str,
    analysis: CallAnalysis,
    lead_score: LeadScore,
) -> int:
    """
    Enregistre un appel complete et retourne l'identifiant genere par SQLite.

    Les objets d'analyse et de score sont serialises en JSON afin de conserver
    leur structure complete dans des colonnes TEXT de la base.
    """

    # timezone.utc garantit une date independante du fuseau horaire local.
    # isoformat permet ensuite de stocker une valeur lisible et stable en texte.
    created_at = datetime.now(timezone.utc).isoformat()

    # get_connection gere l'ouverture, le commit et la fermeture de la base.
    with get_connection() as connection:
        cursor = connection.execute(
            # Les points d'interrogation sont des parametres de requete securises :
            # ils evitent les injections SQL si le transcript contient des caracteres speciaux.
            """
            INSERT INTO calls (
                transcript,
                analysis_json,
                lead_score_json,
                created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                transcript,
                # model_dump_json exporte l'objet Pydantic sous forme de texte JSON.
                analysis.model_dump_json(),
                lead_score.model_dump_json(),
                created_at,
            ),
        )

        return cursor.lastrowid


def get_call(call_id: int):
    """
    Recupere un appel precis par son identifiant.

    Les valeurs JSON presentes en base sont decodees afin que le resultat
    corresponde aux structures attendues par les schemas Pydantic de l'API.
    Renvoie None si aucun appel ne possede cet identifiant.
    """

    # La position du point d'interrogation correspond au premier parametre fourni.
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM calls WHERE id = ?",
            (call_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "id": row["id"],
        "transcript": row["transcript"],
        "analysis": json.loads(row["analysis_json"]),
        "lead_score": json.loads(row["lead_score_json"]),
        "created_at": row["created_at"],
    }


def list_calls(limit: int = 50):
    """
    Recupere une liste compacte des appels les plus recents.

    Les colonnes JSON complets sont decodées uniquement pour extraire les champs
    utiles a l'affichage du resume : resume, intention, localisation et score.
    """

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                created_at,
                analysis_json,
                lead_score_json
            FROM calls
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    calls = []

    for row in rows:
        analysis = json.loads(row["analysis_json"])
        lead_score = json.loads(row["lead_score_json"])

        calls.append(
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "summary": analysis["summary"],
                "intent": analysis["intent"],
                "location": analysis["location"],
                "score": lead_score["score"],
                "category": lead_score["category"],
            }
        )

    return calls
