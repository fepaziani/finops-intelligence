from functools import lru_cache
from typing import Literal

import psycopg
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field

from .copilot import ask
from .core import issues, select, total
from .reports import excel, pdf

app = FastAPI(title="FOCUS | FinOps Intelligence", version="1.0.0")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.get("/")
def home():
    return FileResponse("out/FinOps-Intelligence.html")


def scope(provider, service):
    try:
        return select(provider, service)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/summary")
def summary(provider: str = "", service: str = ""):
    rows, alerts = scope(provider, service)
    return {
        "currency": "USD",
        "alerts": len(alerts),
        **{
            k: total(rows, k)
            for k in (
                "entries",
                "billed",
                "positive_use",
                "credit",
                "effective",
                "missing_tags",
            )
        },
    }


@app.get("/api/alerts")
def alerts(provider: str = "", service: str = ""):
    return scope(provider, service)[1]


@app.get("/api/issues")
def cases(provider: str = "", service: str = ""):
    return list(issues(scope(provider, service)[0]))


class Query(BaseModel):
    question: str = Field(min_length=2, max_length=280)
    provider: str = ""
    service: str = ""


@app.post("/api/ask")
async def query(q: Query):
    scope(q.provider, q.service)
    try:
        return await ask(q.question, q.provider, q.service)
    except TimeoutError as e:
        raise HTTPException(504, "Consulta expirou") from e


class Review(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    case_id: str = Field(max_length=65)
    decision: Literal["investigar", "justificado", "pendente"]
    actor: str = Field(min_length=2, max_length=60)
    note: str = Field(min_length=3, max_length=300)


@lru_cache
def valid_cases():
    return {r["id"] for r in cases()}


@app.post("/api/reviews", status_code=201)
def review(event: Review):
    if event.case_id not in valid_cases():
        raise HTTPException(404, "Caso desconhecido")
    with psycopg.connect(row_factory=dict_row) as db:
        return db.execute(
            "INSERT INTO review_events(case_id,decision,actor,note) VALUES (%s,%s,%s,%s) RETURNING *",
            (event.case_id, event.decision, event.actor, event.note),
        ).fetchone()


@app.get("/api/reviews")
def history():
    with psycopg.connect(row_factory=dict_row) as db:
        return db.execute("SELECT * FROM review_events ORDER BY id").fetchall()


@app.get("/api/report/{fmt}")
def download(fmt: Literal["pdf", "xlsx"], provider: str = "", service: str = ""):
    scope(provider, service)
    fn, typ = (
        (pdf, "application/pdf")
        if fmt == "pdf"
        else (
            excel,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    )
    return Response(
        fn(provider, service),
        media_type=typ,
        headers={"Content-Disposition": f'attachment; filename="FinOps.{fmt}"'},
    )
