import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Column
from sqlmodel import Field, Relationship, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid.uuid4())


class Question(SQLModel, table=True):
    __tablename__ = "questions"

    id: str = Field(default_factory=_new_id, primary_key=True)
    disciplina: str = Field(max_length=100)
    turma: str = Field(max_length=100)
    enunciado: str
    resposta_esperada: str
    criterios: list[str] = Field(sa_column=Column(JSON, nullable=False))
    nota_maxima: float
    created_at: datetime = Field(default_factory=_now)

    #Uma questao tem varias respostas
    responses: list["StudentResponse"] = Relationship(back_populates="question")


class StudentResponse(SQLModel, table=True):
    __tablename__ = "responses"

    id: str = Field(default_factory=_new_id, primary_key=True)
    question_id: str = Field(foreign_key="questions.id", index=True)
    aluno: str = Field(max_length=150)
    turma: str = Field(max_length=100)
    resposta: str
    nota_sugerida: float
    comentario_ia: str
    status: str = Field(default="pendente", index=True)
    created_at: datetime = Field(default_factory=_now)

    #Cada resposta pertence a uma questao
    question: Question | None = Relationship(back_populates="responses")


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True, max_length=100)
    nome: str = Field(max_length=150)
    password_hash: str
    created_at: datetime = Field(default_factory=_now)