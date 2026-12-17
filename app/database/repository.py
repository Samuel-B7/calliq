
# Acces aux enregistrements d'appels dans SQLite.
# Ce module convertit les objets Pydantic en JSON pour les stocker,
# puis reconvertit les donnees JSON en dictionnaires exploites par l'API.
import json
from datetime import datetime, timezone

from app.database.connection import get_connection
from app.models.schemas import CallAnalysis, LeadScore

from datetime import datetime, timezone


def create_callback_task(
    call_id: int | None,
    phone_number: str | None,
    description: str,
    due_at: str | None = None,
) -> int:
    """Create a callback task and return its ID."""
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO callback_tasks (
                call_id,
                phone_number,
                description,
                due_at,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                call_id,
                phone_number,
                description,
                due_at,
                now,
                now,
            ),
        )

        return cursor.lastrowid


def get_callback_task(task_id: int) -> dict | None:
    """Retrieve a callback task by ID."""
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM callback_tasks WHERE id = ?",
            (task_id,),
        ).fetchone()

    return dict(row) if row else None


def list_callback_tasks(
    status: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """List callback tasks, optionally filtered by status."""
    with get_connection() as connection:
        if status:
            rows = connection.execute(
                """
                SELECT * FROM callback_tasks
                WHERE status = ?
                ORDER BY due_at IS NULL, due_at ASC, id DESC
                LIMIT ?
                """,
                (status, limit),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT * FROM callback_tasks
                ORDER BY
                    CASE WHEN status = 'pending' THEN 0 ELSE 1 END,
                    due_at IS NULL,
                    due_at ASC,
                    id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

    return [dict(row) for row in rows]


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


def update_callback_task_status(
    task_id: int,
    status: str,
) -> bool:
    """Update a callback task status."""
    allowed_statuses = {"pending", "completed", "cancelled"}

    if status not in allowed_statuses:
        raise ValueError(f"Invalid status: {status}")

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE callback_tasks
            SET status = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, now, task_id),
        )

    return cursor.rowcount > 0
