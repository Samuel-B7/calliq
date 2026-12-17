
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
    st.header("📌 Suivi des rappels")

    pending_tasks = [task for task in tasks if task["status"] == "pending"]
    completed_tasks = [task for task in tasks if task["status"] == "completed"]
    cancelled_tasks = [task for task in tasks if task["status"] == "cancelled"]

    col1, col2, col3 = st.columns(3)
    col1.metric("À traiter", len(pending_tasks))
    col2.metric("Terminés", len(completed_tasks))
    col3.metric("Annulés", len(cancelled_tasks))

    if not tasks:
        st.info("Aucun rappel pour le moment.")
        return

    for task in tasks:
        with st.container(border=True):
            st.write(f"**Rappel #{task['id']} — {task['description']}**")

            metadata = []
            if task.get("phone_number"):
                metadata.append(task["phone_number"])
            if task.get("call_id") is not None:
                metadata.append(f"Appel #{task['call_id']}")
            if task.get("due_at"):
                metadata.append(f"Échéance : {task['due_at']}")

            if metadata:
                st.caption(" · ".join(metadata))

            status = task["status"]
            if status == "pending":
                st.warning("À traiter")
            elif status == "completed":
                st.success("Terminé")
            else:
                st.caption("Annulé")

            if status == "pending":
                action_cols = st.columns(3)

                phone_number = task.get("phone_number")
                with action_cols[0]:
                    if phone_number:
                        st.link_button(
                            "📞 Appeler",
                            make_tel_url(phone_number),
                            width="stretch",
                        )
                    else:
                        st.button(
                            "📞 Appeler",
                            disabled=True,
                            width="stretch",
                            key=f"call_disabled_{task['id']}",
                        )

                with action_cols[1]:
                    if st.button(
                        "✓ Terminer",
                        key=f"complete_{task['id']}",
                        width="stretch",
                    ):
                        try:
                            update_callback_task_status(task["id"], "completed")
                            st.success("Rappel marqué comme terminé.")
                            st.rerun()
                        except requests.RequestException as error:
                            st.error(f"Impossible de mettre à jour le rappel : {error}")

                with action_cols[2]:
                    if st.button(
                        "✕ Annuler",
                        key=f"cancel_{task['id']}",
                        width="stretch",
                    ):
                        try:
                            update_callback_task_status(task["id"], "cancelled")
                            st.success("Rappel annulé.")
                            st.rerun()
                        except requests.RequestException as error:
                            st.error(f"Impossible de mettre à jour le rappel : {error}")

    st.subheader("Ajouter un rappel")

    call_options = [None] + [call["id"] for call in calls]

    with st.form("create_callback_task_form"):
        selected_call_id = st.selectbox(
            "Associer à un appel (facultatif)",
            options=call_options,
            format_func=lambda value: "Aucun appel associé" if value is None else f"Appel #{value}",
        )
        phone_number = st.text_input(
            "Téléphone du prospect",
            placeholder="+33612345678",
        )
        description = st.text_input(
            "Objet du rappel",
            placeholder="Rappeler pour organiser une visite",
        )
        task_submitted = st.form_submit_button(
            "Créer le rappel",
            type="primary",
        )

    if task_submitted:
        if not phone_number.strip() or not description.strip():
            st.warning("Saisissez un numéro de téléphone et un objet.")
        else:
            try:
                create_callback_task(
                    phone_number=phone_number.strip(),
                    description=description.strip(),
                    call_id=selected_call_id,
                )
                st.success("Rappel créé.")
                st.rerun()
            except requests.RequestException as error:
                st.error(f"Impossible de créer le rappel : {error}")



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

    st.subheader(f"✨ Analyse enregistrée · {source}")

    # Le transcript est disponible dans les deux types de réponse.
    if result.get("transcript"):
        with st.expander("Lire la transcription"):
            st.write(result["transcript"])

    analysis = result["analysis"]
    lead_score = result["lead_score"]

    score_col, summary_col = st.columns([1, 3])
    with score_col:
        st.metric("Score du prospect", f"{lead_score['score']}/100")
        st.progress(lead_score["score"] / 100)
        st.caption(f"Potentiel {lead_score['category']}")
    with summary_col:
        st.markdown("**En bref**")
        st.write(analysis.get("summary") or "Aucun résumé disponible.")

        fact_columns = st.columns(3)
        facts = [
            ("📍 Lieu", analysis.get("location")),
            ("🏠 Type de bien", analysis.get("property_type")),
            ("💰 Budget", analysis.get("budget")),
            ("🗓️ Horizon", analysis.get("timeline")),
            ("🎯 Intérêt", analysis.get("interest_level")),
            ("➡️ Prochaine étape", analysis.get("next_action")),
        ]
        for index, (label, value) in enumerate(facts):
            with fact_columns[index % 3]:
                st.caption(label)
                st.write(value if value not in (None, "") else "—")

    with st.expander("Voir le détail de l'analyse et du score"):
        st.json(analysis)
        reasons = lead_score.get("reasons", [])
        if reasons:
            st.markdown("**Pourquoi ce score ?**")
            for reason in reasons:
                st.markdown(f"- {reason}")

    st.success(f"Appel #{result['id']} enregistré avec succès.")


def display_call_details(call_id: int) -> None:
    """Affiche les détails d'un appel sélectionné."""

    try:
        details = get_call_details(call_id)

        st.subheader(f"📞 Appel #{details['id']}")
        st.caption(f"Analysé le {details.get('created_at', '—')}")
        analysis = details["analysis"]
        lead_score = details["lead_score"]

        score_col, summary_col = st.columns([1, 3])
        with score_col:
            st.metric("Score", f"{lead_score['score']}/100")
            st.progress(lead_score["score"] / 100)
            st.caption(f"Potentiel {lead_score['category']}")
        with summary_col:
            st.markdown("**Résumé de l'échange**")
            st.write(analysis.get("summary") or "Aucun résumé disponible.")
            st.caption(
                f"Intention : {analysis.get('intent', '—')} · "
                f"Localisation : {analysis.get('location') or '—'} · "
                f"Statut : {analysis.get('lead_status', '—')}"
            )
            st.markdown("**Prochaine action**")
            st.write(analysis.get("next_action") or "Aucune action suggérée.")

        detail_tabs = st.tabs(["Transcription", "Qualification", "Détails IA"])
        with detail_tabs[0]:
            st.write(details["transcript"])
        with detail_tabs[1]:
            reasons = lead_score.get("reasons", [])
            if reasons:
                for reason in reasons:
                    st.markdown(f"- {reason}")
            else:
                st.info("Aucune justification de score disponible.")
        with detail_tabs[2]:
            st.json(analysis)

    except requests.RequestException as error:
        st.error(f"Could not retrieve call details: {error}")


# ============================================================
# 4. CHARGEMENT DES DONNÉES
# ============================================================

try:
    calls = get_calls()
except requests.RequestException as error:
    st.error(f"Impossible de joindre l'API CallIQ : {error}")
    st.stop()

try:
    callback_tasks = get_callback_tasks()
except requests.RequestException as error:
    st.error(f"Impossible de récupérer les rappels : {error}")
    callback_tasks = []


# ============================================================
# 5. IDENTITÉ VISUELLE ET SYNTHÈSE
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 92% 0%, rgba(108, 92, 231, .09), transparent 34%),
            #f6f7fb;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e8eaf2;
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 5px 18px rgba(34, 39, 68, .045);
    }
    [data-testid="stMetricLabel"] p { color: #70768b; font-size: .88rem; }
    [data-testid="stMetricValue"] { color: #242744; }
    [data-testid="stTabs"] button { font-weight: 600; }
    .calliq-hero {
        background: linear-gradient(115deg, #242744 0%, #373b68 58%, #6258bd 100%);
        border-radius: 24px;
        color: white;
        padding: 30px 34px;
        margin: 4px 0 24px;
        box-shadow: 0 16px 38px rgba(43, 45, 89, .18);
    }
    .calliq-hero h1 { color: white; margin: 0; font-size: 2rem; }
    .calliq-hero p { color: #d7d9f0; margin: 8px 0 0; font-size: 1rem; }
    .calliq-eyebrow {
        color: #b8b8ff;
        font-size: .74rem;
        font-weight: 700;
        letter-spacing: .14em;
        text-transform: uppercase;
        margin-bottom: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="calliq-hero">
        <div class="calliq-eyebrow">Call intelligence · Votre activité, en un regard</div>
        <h1>📞 CallIQ</h1>
        <p>Transformez chaque conversation en une prochaine action claire.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

total_calls = len(calls)
average_score = (
    sum(call["score"] for call in calls) / total_calls
    if total_calls
    else 0
)
high_quality_leads = sum(call["category"] == "high" for call in calls)
pending_callbacks = sum(task["status"] == "pending" for task in callback_tasks)
high_quality_rate = (
    f"{high_quality_leads / total_calls:.0%}" if total_calls else "—"
)

metric_cols = st.columns(4)
metric_cols[0].metric("Appels analysés", total_calls, help="Historique disponible")
metric_cols[1].metric("Score moyen", f"{average_score:.1f}/100")
metric_cols[2].metric("Leads à fort potentiel", high_quality_leads, high_quality_rate)
metric_cols[3].metric("Rappels à traiter", pending_callbacks)

overview_tab, calls_tab, tasks_tab, analysis_tab = st.tabs(
    ["✨ Vue d'ensemble", "📚 Appels", "📌 Rappels", "＋ Nouvelle analyse"]
)


# ============================================================
# 6. VUE D'ENSEMBLE
# ============================================================

with overview_tab:
    if "last_analysis" in st.session_state:
        display_analysis_result(
            result=st.session_state["last_analysis"],
            source=st.session_state["last_analysis_source"],
        )
        st.divider()

    st.subheader("Le pouls de votre activité")
    if calls:
        calls_df = pd.DataFrame(calls)
        chart_col1, chart_col2 = st.columns(2)

        category_labels = {"high": "Élevé", "medium": "Moyen", "low": "Faible"}
        category_order = ["Élevé", "Moyen", "Faible"]
        category_chart = (
            calls_df["category"]
            .map(category_labels)
            .value_counts()
            .reindex(category_order, fill_value=0)
            .rename("Prospects")
            .to_frame()
        )
        intent_labels = {
            "property_search": "Recherche de bien",
            "pricing_question": "Question de prix",
            "appointment_request": "Demande de visite",
            "complaint": "Réclamation",
            "other": "Autre",
        }
        intent_chart = (
            calls_df["intent"]
            .map(lambda value: intent_labels.get(value, value.replace("_", " ").title()))
            .value_counts()
            .rename("Appels")
            .to_frame()
        )

        with chart_col1:
            st.markdown("**Qualification des prospects**")
            st.bar_chart(category_chart, color="#7067d8")
        with chart_col2:
            st.markdown("**Intentions détectées**")
            st.bar_chart(intent_chart, color="#38a99a")

        if "created_at" in calls_df.columns:
            trend = calls_df.sort_values("created_at").set_index("created_at")[["score"]]
            st.markdown("**Évolution des scores**")
            st.line_chart(trend, color="#7067d8")

        st.subheader("Derniers échanges")
        for call in calls[:4]:
            category_emoji = {"high": "🟢", "medium": "🟡", "low": "⚪"}.get(
                call["category"], "⚪"
            )
            with st.container(border=True):
                summary_col, score_col = st.columns([5, 1])
                with summary_col:
                    st.markdown(
                        f"**{category_emoji} Appel #{call['id']}** · "
                        f"{call.get('created_at', 'Date inconnue')}"
                    )
                    st.write(call.get("summary") or "Résumé non disponible.")
                    st.caption(
                        f"Intention : {intent_labels.get(call.get('intent'), call.get('intent', '—'))}"
                        f" · Lieu : {call.get('location') or 'Non précisé'}"
                    )
                with score_col:
                    st.metric("Score", f"{call['score']}/100")
    else:
        st.info("Aucun appel analysé pour l'instant. Lancez une première analyse pour voir apparaître vos indicateurs.")


# ============================================================
# 7. EXPLORATION ET DÉTAIL DES APPELS
# ============================================================

with calls_tab:
    st.subheader("Explorer les conversations")
    if calls:
        filter_col, search_col = st.columns([1, 2])
        with filter_col:
            category_filter = st.selectbox(
                "Potentiel",
                ["Tous", "Élevé", "Moyen", "Faible"],
            )
        with search_col:
            search_term = st.text_input(
                "Rechercher",
                placeholder="Résumé, lieu ou intention…",
            )

        filtered_calls = calls
        if category_filter != "Tous":
            category_value = {"Élevé": "high", "Moyen": "medium", "Faible": "low"}[
                category_filter
            ]
            filtered_calls = [
                call for call in filtered_calls if call["category"] == category_value
            ]
        if search_term.strip():
            query = search_term.strip().casefold()
            filtered_calls = [
                call
                for call in filtered_calls
                if query
                in " ".join(
                    str(call.get(key) or "")
                    for key in ("summary", "location", "intent")
                ).casefold()
            ]

        table_df = pd.DataFrame(filtered_calls)
        display_columns = [
            column
            for column in ("id", "created_at", "summary", "intent", "location", "score", "category")
            if column in table_df.columns
        ]
        if filtered_calls:
            st.dataframe(
                table_df[display_columns],
                width="stretch",
                hide_index=True,
                column_config={
                    "id": st.column_config.NumberColumn("Appel", format="#%d"),
                    "created_at": st.column_config.TextColumn("Date"),
                    "summary": st.column_config.TextColumn("Résumé", width="large"),
                    "intent": st.column_config.TextColumn("Intention"),
                    "location": st.column_config.TextColumn("Lieu"),
                    "score": st.column_config.ProgressColumn(
                        "Score", min_value=0, max_value=100, format="%d/100"
                    ),
                    "category": st.column_config.TextColumn("Potentiel"),
                },
            )

            call_options = [call["id"] for call in filtered_calls]
            selected_id = st.selectbox(
                "Choisir un appel à consulter",
                call_options,
                format_func=lambda call_id: next(
                    (
                        f"Appel #{call_id} · "
                        f"{next_call.get('summary', '')[:72]}"
                        for next_call in filtered_calls
                        if next_call["id"] == call_id
                    ),
                    f"Appel #{call_id}",
                ),
            )
            if st.button("Afficher la fiche détaillée", type="primary"):
                st.session_state["selected_call"] = selected_id

            if "selected_call" in st.session_state:
                st.divider()
                display_call_details(st.session_state["selected_call"])
        else:
            st.info("Aucun appel ne correspond à ces filtres.")
    else:
        st.info("L'historique est vide. Les appels analysés apparaîtront ici.")


# ============================================================
# 8. RAPPELS
# ============================================================

with tasks_tab:
    display_callback_tasks(callback_tasks)


# ============================================================
# 9. NOUVELLE ANALYSE
# ============================================================

with analysis_tab:
    st.subheader("Donnez une nouvelle dimension à votre prochain appel")
    st.caption("Collez une transcription ou importez un enregistrement audio.")
    transcript_tab, audio_tab = st.tabs(["✍️ Transcription", "🎙️ Fichier audio"])

    with transcript_tab:
        with st.form("analyze_call_form"):
            transcript = st.text_area(
                "Transcription de l'appel",
                height=240,
                placeholder="Collez ici la conversation entre le prospect et votre équipe…",
            )
            submitted = st.form_submit_button(
                "✨ Analyser la conversation",
                type="primary",
                width="stretch",
            )

        if submitted:
            if not transcript.strip():
                st.warning("Ajoutez une transcription avant de lancer l'analyse.")
            else:
                with st.spinner("Analyse de la conversation en cours…"):
                    try:
                        result = analyze_transcript(transcript)
                        st.session_state["last_analysis"] = result
                        st.session_state["last_analysis_source"] = "Transcription"
                        st.session_state["selected_call"] = result["id"]
                        st.rerun()
                    except requests.RequestException as error:
                        st.error(f"L'analyse de la transcription a échoué : {error}")

    with audio_tab:
        uploaded_file = st.file_uploader(
            "Enregistrement du prospect",
            type=["mp3", "wav", "m4a"],
            help="Formats acceptés : MP3, WAV et M4A.",
        )
        if uploaded_file is not None:
            st.audio(uploaded_file)
            if st.button(
                "🎧 Transcrire et analyser",
                type="primary",
                width="stretch",
            ):
                with st.spinner("Transcription et analyse de l'appel en cours…"):
                    try:
                        result = analyze_audio(uploaded_file)
                        st.session_state["last_analysis"] = result
                        st.session_state["last_analysis_source"] = "Audio"
                        st.session_state["selected_call"] = result["id"]
                        st.rerun()
                    except requests.RequestException as error:
                        st.error(f"L'analyse audio a échoué : {error}")
