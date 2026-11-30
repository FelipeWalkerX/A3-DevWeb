from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from app.database import SessionDep, find_question
from app.models import QuestionInput, QuestionOut
from app.tables import Question

router = APIRouter(tags=["Questões"])


@router.get("/api/questions", response_model=list[QuestionOut])
def list_questions(session: SessionDep) -> list[Question]:
    return session.exec(select(Question).order_by(Question.created_at.desc())).all()


@router.post(
    "/api/questions",
    response_model=QuestionOut,
    status_code=status.HTTP_201_CREATED,
)
def create_question(payload: QuestionInput, session: SessionDep) -> Question:
    question = Question(**payload.model_dump())
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


@router.get("/api/questions/{question_id}", response_model=QuestionOut)
def get_question(question_id: str, session: SessionDep) -> Question:
    return find_question(session, question_id)


@router.put("/api/questions/{question_id}", response_model=QuestionOut)
def replace_question(question_id: str, payload: QuestionInput, session: SessionDep) -> Question:
    question = find_question(session, question_id)
    for field, value in payload.model_dump().items():
        setattr(question, field, value)
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


@router.delete("/api/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(question_id: str, session: SessionDep) -> Response:
    question = find_question(session, question_id)
    #Pelo relacionamento, da para saber se a questao ja tem respostas
    if question.responses:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível excluir uma questão que já possui respostas.",
        )
    session.delete(question)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)