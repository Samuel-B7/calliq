
# Routes HTTP FastAPI pour l'analyse, l'enregistrement et la consultation des appels.
# Chaque fonction transforme les exceptions metier ou techniques en reponses HTTP
# claires, avec un code de statut adapte au probleme rencontre.

from pathlib import Path
from fastapi import UploadFile, File

from app.services.speech_to_text import transcribe_audio

from anthropic import APIError
from fastapi import APIRouter, HTTPException, Query

from app.models.schemas import (
    TranscriptRequest,
    CallHistoryItem,
    CallDetailResponse,
)

from app.database.repository import (
    save_call,
    get_call,
    list_calls,
)

from app.services.llm_analysis import analyze_call
from app.services.lead_scoring import calculate_lead_score

from app.models.schemas import CallbackTaskCreate, CallbackTaskResponse
from app.database.repository import (
    create_callback_task,
    get_callback_task,
    list_callback_tasks,
    update_callback_task_status,
)

router = APIRouter()


# 1. Analyze a transcript and save the result
@router.post(
    "/analyze",
    response_model=CallDetailResponse,
)
def analyze_transcript(
    request: TranscriptRequest,
) -> CallDetailResponse:
    """
    Analyse un transcript, calcule son score puis enregistre le resultat.

    Le flux est volontairement sequentiel : l'analyse doit reussir avant le calcul,
    l'enregistrement avant la nouvelle lecture, afin d'eviter de retourner une
    valeur qui n'aurait pas ete conservee en base.
    """

    try:
        # Demande a Claude une extraction structuree conforme a CallAnalysis.
        analysis = analyze_call(request.transcript)

        # Applique les regles de qualification commerciales deterministes.
        lead_score = calculate_lead_score(analysis)

        # Persiste le transcript original et les deux resultats JSON.
        call_id = save_call(
            transcript=request.transcript,
            analysis=analysis,
            lead_score=lead_score,
        )

        call = get_call(call_id)

        if call is None:
            raise HTTPException(
                status_code=500,
                detail="Could not retrieve the saved call.",
            )

        return CallDetailResponse(**call)

    except ValueError as error:
        # Une valeur metier invalide correspond a une mauvaise requete du client.
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except APIError as error:
        # Une erreur Anthropic est externe au serveur : 502 indique qu'un service aval
        # necessaire au traitement est indisponible.
        raise HTTPException(
            status_code=502,
            detail="The AI analysis service is temporarily unavailable.",
        ) from error


# 2. Retrieve the call history
@router.get(
    "/calls",
    response_model=list[CallHistoryItem],
)
def get_calls(
    limit: int = Query(default=50, ge=1, le=100),
) -> list[CallHistoryItem]:
    """
    Retourne les appels les plus recents sous forme compacte.

    Query valide la limite HTTP : elle doit etre comprise entre 1 et 100.
    """

    return list_calls(limit=limit)


# 3. Retrieve one specific call
@router.get(
    "/calls/{call_id}",
    response_model=CallDetailResponse,
)
def get_call_details(
    call_id: int,
) -> CallDetailResponse:
    """
    Retourne le transcript, l'analyse complete et le score d'un appel precise.

    Si l'identifiant ne correspond a aucun enregistrement, une reponse 404 claire
    est renvoyee au lieu d'une valeur vide.
    """

    call = get_call(call_id)

    if call is None:
        raise HTTPException(
            status_code=404,
            detail="Call not found.",
        )

    return CallDetailResponse(**call)



@router.post("/analyze-audio", response_model=CallDetailResponse)
def analyze_audio(file: UploadFile = File(...)) -> CallDetailResponse:
    # 1. Validate file extension
    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".mp3", ".wav", ".m4a"]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format. Use MP3, WAV or M4A.",
        )

    try:
        # 2. Transcribe audio with ElevenLabs
        transcript = transcribe_audio(file.file)

        if not transcript:
            raise HTTPException(
                status_code=422,
                detail="No speech could be transcribed from the audio.",
            )

        # 3. Analyze transcript with Claude
        analysis = analyze_call(transcript)

        # 4. Calculate lead score
        lead_score = calculate_lead_score(analysis)

        # 5. Save call in SQLite
        call_id = save_call(
            transcript=transcript,
            analysis=analysis,
            lead_score=lead_score,
        )

        # 6. Retrieve saved call
        call = get_call(call_id)

        if call is None:
            raise HTTPException(
                status_code=500,
                detail="Could not retrieve the saved call.",
            )

        return CallDetailResponse(**call)

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except APIError as error:
        raise HTTPException(
            status_code=502,
            detail="An external AI service is temporarily unavailable.",
        ) from error

    finally:
        file.file.close()


@router.post("/tasks", response_model=CallbackTaskResponse, status_code=201)
def create_task(payload: CallbackTaskCreate):
    task_id = create_callback_task(
        call_id=payload.call_id,
        phone_number=payload.phone_number,
        description=payload.description,
        due_at=payload.due_at.isoformat() if payload.due_at else None,
    )

    task = get_callback_task(task_id)
    return CallbackTaskResponse(**task)


@router.get("/tasks", response_model=list[CallbackTaskResponse])
def get_tasks(status: str | None = None):
    if status and status not in {"pending", "completed", "cancelled"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid task status.",
        )

    return list_callback_tasks(status=status)


@router.get("/tasks/{task_id}", response_model=CallbackTaskResponse)
def get_task(task_id: int):
    task = get_callback_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found.",
        )

    return CallbackTaskResponse(**task)


@router.patch("/tasks/{task_id}/status")
def update_task_status(task_id: int, status: str):
    updated = update_callback_task_status(
        task_id=task_id,
        status=status,
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Task not found.",
        )

    return get_callback_task(task_id)
