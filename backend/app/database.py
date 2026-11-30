import json
import re
from pathlib import Path
from typing import Annotated, Iterator

from fastapi import Depends, HTTPException
from sqlmodel import Session, SQLModel, create_engine, select

from app.auth.security import hash_password
from app.config import ADMIN_NAME, ADMIN_PASSWORD, ADMIN_USERNAME, DATABASE_URL
from app.tables import Question, StudentResponse, User

SEED_DIR = Path(__file__).resolve().parent / "seed"


def _engine_url(url: str) -> str:
    #O Neon entrega a URL como postgresql://, mas o driver instalado e o psycopg 3
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


_url = _engine_url(DATABASE_URL)
if _url.startswith("sqlite"):
    Path("data").mkdir(exist_ok=True)
    engine = create_engine(_url, connect_args={"check_same_thread": False})
else:
    #pool_pre_ping testa a conexao antes de usar (o Neon fecha conexoes paradas)
    engine = create_engine(_url, pool_pre_ping=True)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


#Atalho para usar nas rotas: session: SessionDep
SessionDep = Annotated[Session, Depends(get_session)]


def _load_seed_file(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as seed_file:
        return json.load(seed_file)


def _normalize_criteria(value: str | list[str]) -> list[str]:
    if isinstance(value, str):
        value = re.split(r"\s*[;,]\s*|\s+e\s+", value.strip(), flags=re.IGNORECASE)
    return [criterion.strip() for criterion in value if criterion.strip()]


def initialize_database() -> None:
    #Cria as tabelas que ainda nao existem (nao apaga nada que ja esta no banco)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        #Professor definido nas variaveis de ambiente, criado so na primeira vez
        if find_user(session, ADMIN_USERNAME) is None:
            session.add(
                User(
                    username=ADMIN_USERNAME,
                    nome=ADMIN_NAME,
                    password_hash=hash_password(ADMIN_PASSWORD),
                )
            )
            session.commit()

        #Dados de exemplo so entram se o banco estiver vazio
        if session.exec(select(Question)).first() is not None:
            return

        questions = _load_seed_file(SEED_DIR / "questoes.json")
        responses = _load_seed_file(SEED_DIR / "respostas.json")
        turma_by_question = {}
        for item in questions:
            question = Question(
                id=str(item["id"]),
                disciplina=item["disciplina"],
                turma=item["turma"],
                enunciado=item["enunciado"],
                resposta_esperada=item["respostaEsperada"],
                criterios=_normalize_criteria(item["criterios"]),
                nota_maxima=item["notaMaxima"],
            )
            turma_by_question[question.id] = question.turma
            session.add(question)
        session.commit()

        for item in responses:
            question_id = str(item["questaoId"])
            session.add(
                StudentResponse(
                    id=str(item["id"]),
                    question_id=question_id,
                    aluno=item["aluno"],
                    turma=item.get("turma", turma_by_question[question_id]),
                    resposta=item.get("resposta", item.get("texto", "")).strip(),
                    nota_sugerida=item["notaSugerida"],
                    comentario_ia=item["comentarioIA"],
                    status=item["status"],
                )
            )
        session.commit()


def find_question(session: Session, question_id: str) -> Question:
    question = session.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")
    return question


def find_user(session: Session, username: str) -> dict | None:
    user = session.exec(select(User).where(User.username == username)).first()
    return user.model_dump() if user else None