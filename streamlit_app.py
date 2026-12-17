
"""
CallIQ — Streamlit Dashboard

Interface utilisateur permettant de :
- Consulter les statistiques des appels.
- Parcourir l'historique et les détails des appels.
- Analyser un transcript directement.
- Envoyer un fichier audio pour transcription et analyse.

L'application Streamlit communique avec le backend FastAPI.
"""

from typing import Any
import re

import pandas as pd
import requests
import streamlit as st


# ============================================================
# 1. CONFIGURATION
# ============================================================

API_URL = "http://127.0.0.1:8000/api/v1"

# Configuration générale de la page.
st.set_page_config(
    page_title="CallIQ Dashboard",
    page_icon="📞",
    layout="wide",
)


# ============================================================
# 2. COMMUNICATION AVEC L'API
# ============================================================

def api_request(
    method: str,
    endpoint: str,
    timeout: int = 10,
    **kwargs: Any,
) -> Any:
    """
    Centralise les requêtes HTTP vers FastAPI.

    Avantages :
    - Une seule fonction pour gérer les requêtes GET et POST.
    - Gestion uniforme des erreurs HTTP.
    - Récupération du message d'erreur fourni par FastAPI.
    """

    response = requests.request(
        method=method,
        url=f"{API_URL}{endpoint}",
        timeout=timeout,
        **kwargs,
    )

    try:
        response.raise_for_status()

    except requests.HTTPError as error:
        # FastAPI renvoie généralement le détail de l'erreur
        # dans le champ JSON "detail".
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        raise requests.HTTPError(
            f"API error ({response.status_code}): {detail}",
            response=response,
        ) from error

    return response.json()


def get_calls() -> list[dict[str, Any]]:
    """Récupère l'historique des appels."""

    return api_request(
        method="GET",
        endpoint="/calls",
    )


def get_call_details(call_id: int) -> dict[str, Any]:
    """Récupère les informations détaillées d'un appel."""

    return api_request(
        method="GET",
        endpoint=f"/calls/{call_id}",
    )


def analyze_transcript(transcript: str) -> dict[str, Any]:
    """
    Envoie un transcript à l'API pour :
    - L'analyse avec Claude.
    - Le calcul du lead score.
    - La sauvegarde en base de données.
    """

    return api_request(
        method="POST",
        endpoint="/analyze",
        timeout=120,
        json={"transcript": transcript},
    )


def analyze_audio(uploaded_file: Any) -> dict[str, Any]:
    """
    Envoie un fichier audio à l'API.

    Le backend prend ensuite en charge :
    1. La transcription avec ElevenLabs.
    2. L'analyse du transcript avec Claude.
    3. Le calcul du lead score.
    4. La sauvegarde dans SQLite.
    """

    files = {
        "file": (
            uploaded_file.name,
            uploaded_file.getvalue(),
            uploaded_file.type or "application/octet-stream",
        )
    }

    return api_request(
        method="POST",
        endpoint="/analyze-audio",
        timeout=180,
        files=files,
    )



def get_callback_tasks() -> list[dict[str, Any]]:
    """Récupère les tâches de rappel."""
    return api_request(
        method="GET",
        endpoint="/tasks",
    )


def create_callback_task(
    phone_number: str,
    description: str,
    call_id: int | None = None,
) -> dict[str, Any]:
    """Crée une tâche de rappel."""
    return api_request(
        method="POST",
        endpoint="/tasks",
        json={
            "call_id": call_id,
            "phone_number": phone_number,
            "description": description,
            "due_at": None,
        },
    )


def update_callback_task_status(
    task_id: int,
    status: str,
) -> dict[str, Any]:
    """Met à jour le statut d'une tâche de rappel."""
    return api_request(
        method="PATCH",
        endpoint=f"/tasks/{task_id}/status",
        params={"status": status},
    )


def make_tel_url(phone_number: str) -> str:
    """Construit un lien tel: à partir d'un numéro."""
    normalized = re.sub(r"[^0-9+]", "", phone_number)
    return f"tel:{normalized}"


def display_callback_tasks(tasks: list[dict[str, Any]]) -> None:
    """Affiche les tâches de rappel et leurs actions."""
    st.header("Callback Tasks")

    pending_tasks = [task for task in tasks if task["status"] == "pending"]
    completed_tasks = [task for task in tasks if task["status"] == "completed"]
    cancelled_tasks = [task for task in tasks if task["status"] == "cancelled"]

    col1, col2, col3 = st.columns(3)
    col1.metric("Pending", len(pending_tasks))
    col2.metric("Completed", len(completed_tasks))
    col3.metric("Cancelled", len(cancelled_tasks))

    if not tasks:
        st.info("No callback tasks yet.")
        return

    for task in tasks:
        with st.container(border=True):
            st.write(f"**Task #{task['id']} — {task['description']}**")

            metadata = []
            if task.get("phone_number"):
                metadata.append(task["phone_number"])
            if task.get("call_id") is not None:
                metadata.append(f"Call #{task['call_id']}")
            if task.get("due_at"):
                metadata.append(f"Due: {task['due_at']}")

            if metadata:
                st.caption(" · ".join(metadata))

            status = task["status"]
            if status == "pending":
                st.warning("Pending")
            elif status == "completed":
                st.success("Completed")
            else:
                st.caption("Cancelled")

            if status == "pending":
                action_cols = st.columns(3)

                phone_number = task.get("phone_number")
                with action_cols[0]:
                    if phone_number:
                        st.link_button(
                            "📞 Call",
                            make_tel_url(phone_number),
                            use_container_width=True,
                        )
                    else:
                        st.button(
                            "📞 Call",
                            disabled=True,
                            use_container_width=True,
                            key=f"call_disabled_{task['id']}",
                        )

                with action_cols[1]:
                    if st.button(
                        "✓ Complete",
                        key=f"complete_{task['id']}",
                        use_container_width=True,
                    ):
                        try:
                            update_callback_task_status(task["id"], "completed")
                            st.success("Task marked as completed.")
                            st.rerun()
                        except requests.RequestException as error:
                            st.error(f"Could not update task: {error}")

                with action_cols[2]:
                    if st.button(
                        "✕ Cancel",
                        key=f"cancel_{task['id']}",
                        use_container_width=True,
                    ):
                        try:
                            update_callback_task_status(task["id"], "cancelled")
                            st.success("Task cancelled.")
                            st.rerun()
                        except requests.RequestException as error:
                            st.error(f"Could not update task: {error}")

    st.subheader("Create a Callback Task")

    call_options = [None] + [call["id"] for call in calls]

    with st.form("create_callback_task_form"):
        selected_call_id = st.selectbox(
            "Link to an existing call (optional)",
            options=call_options,
            format_func=lambda value: "No linked call" if value is None else f"Call #{value}",
        )
        phone_number = st.text_input(
            "Prospect phone number",
            placeholder="+972501234567",
        )
        description = st.text_input(
            "Task description",
            placeholder="Call the prospect to arrange a viewing",
        )
        task_submitted = st.form_submit_button(
            "Create Task",
            type="primary",
        )

    if task_submitted:
        if not phone_number.strip() or not description.strip():
            st.warning("Please enter both a phone number and a description.")
        else:
            try:
                create_callback_task(
                    phone_number=phone_number.strip(),
                    description=description.strip(),
                    call_id=selected_call_id,
                )
                st.success("Callback task created.")
                st.rerun()
            except requests.RequestException as error:
                st.error(f"Could not create callback task: {error}")



# ============================================================
# 3. FONCTIONS D'AFFICHAGE
# ============================================================

def display_analysis_result(
    result: dict[str, Any],
    source: str,
) -> None:
    """
    Affiche le résultat d'une analyse, qu'elle provienne
    d'un transcript ou d'un fichier audio.
    """

    st.subheader(f"Analysis Result — {source}")

    # Le transcript est disponible dans les deux types de réponse.
    if result.get("transcript"):
        with st.expander("View transcript"):
            st.write(result["transcript"])

    analysis = result["analysis"]
    lead_score = result["lead_score"]

    # Présentation synthétique du score.
    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Lead Score",
            f"{lead_score['score']}/100",
        )

    with col2:
        st.metric(
            "Lead Category",
            lead_score["category"].upper(),
        )

    # Informations extraites par Claude.
    st.write("**AI Analysis**")
    st.json(analysis)

    # Raisons expliquant le score calculé.
    st.write("**Scoring Reasons**")

    for reason in lead_score.get("reasons", []):
        st.write(f"- {reason}")

    st.success(
        f"Call #{result['id']} successfully saved."
    )


def display_call_details(call_id: int) -> None:
    """Affiche les détails d'un appel sélectionné."""

    try:
        details = get_call_details(call_id)

        st.subheader(f"Call #{details['id']} — Details")

        st.write("**Transcript**")
        st.write(details["transcript"])

        st.write("**AI Analysis**")
        st.json(details["analysis"])

        lead_score = details["lead_score"]

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Lead Score",
                f"{lead_score['score']}/100",
            )

        with col2:
            st.metric(
                "Category",
                lead_score["category"].upper(),
            )

        st.write("**Scoring Reasons**")

        for reason in lead_score.get("reasons", []):
            st.write(f"- {reason}")

    except requests.RequestException as error:
        st.error(f"Could not retrieve call details: {error}")


# ============================================================
# 4. EN-TÊTE
# ============================================================

st.title("📞 CallIQ")
st.subheader("AI-powered Call Intelligence Platform")

st.divider()


# ============================================================
# 5. CHARGEMENT DE L'HISTORIQUE
# ============================================================

try:
    calls = get_calls()

except requests.RequestException as error:
    st.error(f"Unable to connect to the CallIQ API: {error}")
    st.stop()

try:
    callback_tasks = get_callback_tasks()
except requests.RequestException as error:
    st.error(f"Unable to retrieve callback tasks: {error}")
    callback_tasks = []


# ============================================================
# 6. INDICATEURS PRINCIPAUX
# ============================================================

total_calls = len(calls)

# Moyenne du lead score, avec protection contre une liste vide.
average_score = (
    sum(call["score"] for call in calls) / total_calls
    if total_calls
    else 0
)

# Nombre de prospects classés dans la catégorie "high".
high_quality_leads = sum(
    call["category"] == "high"
    for call in calls
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Calls",
    total_calls,
)

col2.metric(
    "Average Lead Score",
    f"{average_score:.1f}/100",
)

col3.metric(
    "High-quality Leads",
    high_quality_leads,
)

st.divider()


# ============================================================
# 7. CALLBACK TASKS
# ============================================================

display_callback_tasks(callback_tasks)

st.divider()


# ============================================================
# 8. DERNIÈRE ANALYSE EFFECTUÉE
# ============================================================

# Streamlit réexécute le script après certaines interactions.
# session_state permet de conserver le dernier résultat entre
# ces réexécutions.
if "last_analysis" in st.session_state:

    last_result = st.session_state["last_analysis"]
    last_source = st.session_state["last_analysis_source"]

    display_analysis_result(
        result=last_result,
        source=last_source,
    )

    st.divider()


# ============================================================
# 9. HISTORIQUE DES APPELS
# ============================================================

st.header("Call History")

if calls:

    # Transformation de la réponse JSON en tableau pandas.
    df = pd.DataFrame(calls)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
    )

    # Sélection d'un appel à consulter.
    call_ids = [call["id"] for call in calls]

    selected_id = st.selectbox(
        "Select a call to inspect",
        call_ids,
    )

    if st.button("View Call Details"):

        st.session_state["selected_call"] = selected_id

    # Affichage des détails de l'appel sélectionné.
    if "selected_call" in st.session_state:

        display_call_details(
            st.session_state["selected_call"]
        )

else:
    st.info("No calls have been analyzed yet.")


st.divider()


# ============================================================
# 10. ANALYSE D'UN NOUVEAU TRANSCRIPT
# ============================================================

st.header("Analyze a New Call")

with st.form("analyze_call_form"):

    transcript = st.text_area(
        "Paste the call transcript",
        height=200,
        placeholder="Enter the phone call transcript here...",
    )

    submitted = st.form_submit_button(
        "Analyze Transcript",
        type="primary",
    )

if submitted:

    if not transcript.strip():

        st.warning("Please enter a transcript.")

    else:

        with st.spinner("Analyzing call with Claude..."):

            try:
                result = analyze_transcript(transcript)

                # Sauvegarde du résultat dans la session Streamlit.
                st.session_state["last_analysis"] = result
                st.session_state["last_analysis_source"] = "Transcript"

                # Sélection automatique du nouvel appel.
                st.session_state["selected_call"] = result["id"]

                # Recharge le dashboard pour actualiser les KPI
                # et l'historique avec le nouvel appel.
                st.rerun()

            except requests.RequestException as error:
                st.error(f"Transcript analysis failed: {error}")


st.divider()


# ============================================================
# 11. ANALYSE D'UN FICHIER AUDIO
# ============================================================

st.header("Analyze an Audio Call")

uploaded_file = st.file_uploader(
    "Upload a prospect audio recording",
    type=["mp3", "wav", "m4a"],
)

if uploaded_file is not None:

    # Permet d'écouter le fichier avant de lancer l'analyse.
    st.audio(uploaded_file)

    if st.button(
        "Transcribe and Analyze Audio",
        type="primary",
    ):

        with st.spinner(
            "Transcribing audio and analyzing the call..."
        ):

            try:
                result = analyze_audio(uploaded_file)

                # Conserve le résultat après le rafraîchissement.
                st.session_state["last_analysis"] = result
                st.session_state["last_analysis_source"] = "Audio"

                # Le nouvel appel devient automatiquement
                # l'appel sélectionné dans l'historique.
                st.session_state["selected_call"] = result["id"]

                # Actualise les statistiques et l'historique.
                st.rerun()

            except requests.RequestException as error:
                st.error(f"Audio analysis failed: {error}")
