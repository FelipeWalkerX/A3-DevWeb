from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlmodel import Session, select

from app.correction import suggest_correction
from app.database import SessionDep, find_question
from app.models import ResponseInput, ResponseOut, ResponseStatusUpdate
from app.tables import StudentResponse

router = APIRouter(tags=["Respostas"])


def find_response(session: Session, response_id: str) -> StudentResponse:
    response = session.get(StudentResponse, response_id)
    if response is None:
        raise HTTPException(status_code=404, detail="Resposta não encontrada.")
    return response


@router.get("/api/responses", response_model=list[ResponseOut])
def list_responses(
    session: SessionDep,
    response_status: Literal["pendente", "revisada"] | None = Query(
        default=None, alias="status"
    ),
) -> list[StudentResponse]:
    query = select(StudentResponse).order_by(StudentResponse.created_at.desc())
    if response_status:
        query = query.where(StudentResponse.status == response_status)
    return session.exec(query).all()


@router.post(
    "/api/responses",
    response_model=ResponseOut,
    status_code=status.HTTP_201_CREATED,
)
def create_response(payload: ResponseInput, session: SessionDep) -> StudentResponse:
    question = find_question(session, payload.question_id)
    correction = suggest_correction(question.model_dump(), payload.resposta)
    response = StudentResponse(
        question_id=question.id,
        aluno=payload.aluno,
        turma=payload.turma or question.turma,
        resposta=payload.resposta,
        nota_sugerida=correction["nota_sugerida"],
        comentario_ia=correction["comentario_ia"],
    )
    session.add(response)
    session.commit()
    session.refresh(response)
    return response


@router.get("/api/responses/{response_id}", response_model=ResponseOut)
def get_response(response_id: str, session: SessionDep) -> StudentResponse:
    return find_response(session, response_id)


@router.patch("/api/responses/{response_id}", response_model=ResponseOut)
def update_response_status(
    response_id: str, payload: ResponseStatusUpdate, session: SessionDep
) -> StudentResponse:
    response = find_response(session, response_id)
    response.status = payload.status
    session.add(response)
    session.commit()
    session.refresh(response)
    return response


@router.delete("/api/responses/{response_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_response(response_id: str, session: SessionDep) -> Response:
    response = find_response(session, response_id)
    session.delete(response)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)