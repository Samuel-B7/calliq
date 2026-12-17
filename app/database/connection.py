# Gestion centralisee des connexions SQLite et initialisation de la base de donnees.
# Ce module fournit une ouverture propre des connexions et garantit leur fermeture,
# afin que tous les autres modules accedent a SQLite de maniere uniforme.
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


# Permet de remplacer l'emplacement de la base avec CALLIQ_DB_PATH.
# Sans variable d'environnement, la base est creee dans data/calliq.db.
DB_PATH = Path(
    os.getenv("CALLIQ_DB_PATH", "data/calliq.db")
)


@contextmanager
def get_connection():
    """
    Ouvre une connexion SQLite utilisable dans un bloc with.

    Cette fonction est un gestionnaire de contexte :
    - elle cree le dossier de destination si necessaire ;
    - elle ouvre la base SQLite ;
    - elle configure les lignes comme des objets nommes ;
    - elle valide les modifications pendant le contexte ;
    - elle ferme automatiquement la connexion a la fin.

    Yield permet de transmettre temporairement la connexion au code appelant,
    puis de reprendre ici pour effectuer le nettoyage final.
    """

    # Le dossier parent doit exister avant que sqlite3.connect tente de creer le fichier.
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Cette connexion represente la session utilisee pour lire ou modifier la base.
    connection = sqlite3.connect(DB_PATH)

    # sqlite3.Row permet d'acceder a une colonne par son nom, par exemple row["id"].
    connection.row_factory = sqlite3.Row

    try:
        # Le bloc with enregistre automatiquement les changements en cas de succes
        # et annule les changements en cas d'erreur levee dans le contexte appelant.
        with connection:
            yield connection
    finally:
        # Le bloc finally est execute dans tous les cas : succes, exception ou interruption.
        # Fermer la connexion libere les ressources du pilote SQLite.
        connection.close()


def init_db():
    """
    Initialise la base en creant la table calls si elle n'existe pas encore.

    Cette operation est inoffensive lorsqu'elle est repetee, grace a
    CREATE TABLE IF NOT EXISTS. Elle peut donc etre appelee au demarrage
    de l'application sans dupliquer la table ni les informations qu'elle contient.
    """

    # L'ouverture et la fermeture de la connexion sont gerees par get_connection.
    with get_connection() as connection:
        connection.execute(
            # CREATE TABLE definit le schema de la table calls.
            # IF NOT EXISTS evite toute erreur si la table a deja ete initialisee.
            # Les contraintes NOT NULL garantissent que les champs importants ne restent pas vides.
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