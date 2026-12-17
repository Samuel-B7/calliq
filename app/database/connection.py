
# Gestion centralisee des connexions SQLite et initialisation de la base.
# Ce module centralise l'acces a la base et definit les tables de l'application.

import os
import sqlite3

from contextlib import contextmanager
from pathlib import Path


# Emplacement de la base de donnees.
# CALLIQ_DB_PATH permet de personnaliser cet emplacement.
DB_PATH = Path(
    os.getenv("CALLIQ_DB_PATH", "data/calliq.db")
)


@contextmanager
def get_connection():
    """
    Ouvre une connexion SQLite et garantit sa fermeture.

    - Cree le dossier de destination si necessaire.
    - Active les cles etrangeres SQLite.
    - Permet d'acceder aux colonnes par leur nom.
    - Valide les transactions en cas de succes.
    - Ferme toujours la connexion.
    """

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)

    # Permet d'acceder aux colonnes avec row["id"].
    connection.row_factory = sqlite3.Row

    # SQLite desactive les contraintes de cles etrangeres par defaut.
    # Cette instruction les active pour chaque nouvelle connexion.
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db():
    """
    Initialise les tables de CallIQ.

    CREATE TABLE IF NOT EXISTS permet de relancer cette fonction
    sans supprimer les donnees deja presentes.
    """

    with get_connection() as connection:

        # ----------------------------------------------------
        # TABLE 1 : CALLS
        # Stocke les appels et leurs analyses IA.
        # ----------------------------------------------------

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transcript TEXT NOT NULL,
                analysis_json TEXT NOT NULL,
                lead_score_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        # ----------------------------------------------------
        # TABLE 2 : CALLBACK_TASKS
        # Stocke les actions commerciales a effectuer.
        # ----------------------------------------------------

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS callback_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                call_id INTEGER,

                phone_number TEXT,

                description TEXT NOT NULL,

                due_at TEXT,

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (
                        status IN (
                            'pending',
                            'completed',
                            'cancelled'
                        )
                    ),

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                FOREIGN KEY (call_id)
                    REFERENCES calls(id)
                    ON DELETE SET NULL
            )
            """
        )

        # Index pour accelerer la recherche des taches
        # par statut et par date de rappel.
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_callback_tasks_status_due
            ON callback_tasks(status, due_at)
            """
        )

        # Index pour retrouver rapidement les taches
        # associees a un appel.
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_callback_tasks_call_id
            ON callback_tasks(call_id)
            """
        )
