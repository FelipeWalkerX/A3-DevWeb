from fastapi import APIRouter

from app.correction import suggest_correction
from app.database import SessionDep, find_question
from app.models import CorrectionInput, CorrectionOut

router = APIRouter(tags=["Correção com IA"])


@router.post("/api/corrections", response_model=CorrectionOut)
def preview_correction(payload: CorrectionInput, session: SessionDep) -> dict:
    question = find_question(session, payload.question_id)
    return suggest_correction(question.model_dump(), payload.resposta)