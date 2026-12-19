"""Optional local generation. Only the computed summary leaves the graph."""

import asyncio
import os
import re

import httpx

TOPICS = {
    "tags": "tags e centros de custo",
    "credito": "créditos e ajustes da fatura",
    "custo": "conciliação da fatura",
    "alertas": "picos de consumo",
    "ranking": "concentração de gastos por serviço",
    "auditoria": "possíveis cobranças repetidas",
    "descontos": "preços de lista e contrato",
}
MODEL = "qwen2.5:0.5b"


async def interpret(state):
    host = os.getenv("FOCO_OLLAMA", "")
    if not host or not state.get("evidence"):
        return {"generation": "off"}
    fallback = {"generation": "fallback"}
    if host not in {"127.0.0.1", "ollama"}:
        return fallback
    prompt = (
        "Você é analista de FinOps. Escreva em português uma única pergunta curta para investigar "
        + TOPICS[state["metric"]]
        + ". Comece com Qual, Quais, Como ou Que. "
        "Sem números, valores, comandos ou conclusões. Termine com ponto de interrogação. "
        "Use o resumo como contexto financeiro: " + state["answer"][:600]
    )
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
            "num_predict": 64,
            "num_ctx": 1536,
            "num_thread": 2,
        },
    }
    try:
        async with (
            asyncio.timeout(15),
            httpx.AsyncClient(trust_env=False, timeout=14) as client,
        ):
            response = await client.post(
                f"http://{host}:11434/api/generate", json=payload
            )
            response.raise_for_status()
            obj = response.json()
            if (
                not isinstance(obj, dict)
                or obj.get("done") is not True
                or not isinstance(obj.get("response"), str)
            ):
                return fallback
            question = obj["response"].strip()
            if not re.fullmatch(
                r"(Qual|Quais|Como|Que) [a-zA-ZÀ-ÿ ,'-]{10,185}\?", question
            ):
                return fallback
            if re.search(
                "garant|confirmad|comprovad|fraude|deslig|apag|exclu|cancel|senha|chave|token",
                question,
                re.IGNORECASE,
            ):
                return fallback
            return {"generation": MODEL, "follow_up": question}
    except (TimeoutError, httpx.HTTPError, ValueError):
        return fallback
