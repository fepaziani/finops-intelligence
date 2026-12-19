import asyncio
import re
import sys
import unicodedata
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sklearn.feature_extraction.text import TfidfVectorizer

from .core import data
from .narrative import interpret

TOPICS = {
    "alertas": "alertas anomalia anomalias picos aumento atipico desvio desvios crescimento anormal",
    "auditoria": "auditoria inconsistencias duplicadas duplicidade duplicados repetidos revisar suspeitas divergencias repeticoes",
    "credito": "creditos credito estornos ajustes",
    "tags": "tags tag alocacao sem classificacao classificacao rotulos",
    "descontos": "economia economizamos descontos contrato contratado tabela lista preco negociado",
    "ranking": "maiores principais recursos servicos top cinco 5 concentram ranking mais caros",
    "custo": "quanto gasto gastei faturamento custo total liquido fatura despesas efetivo consumo gastos",
}
TOOLS = {
    "audit": ["alertas", "auditoria"],
    "optimize": ["tags", "descontos"],
    "billing": ["custo", "credito", "ranking"],
}


def normalize(q):
    return unicodedata.normalize("NFKD", q.lower()).encode("ascii", "ignore").decode()


def classify(q):
    text = normalize(q)
    if re.search(
        r"\b(amanha|previsao|prever|futuro|proxim[ao]|ontem|semana|mes|hoje|reais|apague|delete|drop|desligue|orcamento|20\d\d)\b",
        text,
    ):
        return None
    for topic, pattern in {
        "tags": r"\btags?\b",
        "auditoria": r"duplic|audit|repeti",
        "credito": r"credit|estorno",
        "alertas": r"alert|anomal|pico",
        "descontos": r"econom|desconto",
        "ranking": r"maiores|ranking|top ",
    }.items():
        if re.search(pattern, text):
            return topic
    vector = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    matrix = vector.fit_transform(TOPICS.values())
    scores = (matrix @ vector.transform([text]).T).toarray().ravel()
    return list(TOPICS)[scores.argmax()] if scores.max() >= 0.15 else None


class State(TypedDict, total=False):
    question: str
    provider: str
    service: str
    metric: str
    tool: str
    answer: str
    evidence: str
    generation: str
    follow_up: str


def router(s):
    q = normalize(s["question"])
    metric = classify(q)
    providers = {r["provider"] for r in data()["daily"]}
    found = {p for p in providers if normalize(p) in q}
    if "azure" in q:
        found.add("Microsoft")
    if "gcp" in q or "google" in q:
        found.add("Google Cloud")
    if (
        not metric
        or len(found) > 1
        or (found and s["provider"] and s["provider"] not in found)
    ):
        return {
            "tool": "stop",
            "answer": "Consulte custo, ranking, créditos, tags, descontos, auditoria ou alertas. Use um provedor por vez e o período disponível.",
        }
    return {
        "tool": next(k for k, v in TOOLS.items() if metric in v),
        "metric": metric,
        "provider": next(iter(found), s["provider"]),
    }


async def specialist(s):
    params = StdioServerParameters(command=sys.executable, args=["-m", "finops.tools"])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
        await client.initialize()
        await client.list_tools()
        result = await client.call_tool(
            s["tool"], {k: s[k] for k in ("metric", "provider", "service")}
        )
        if result.isError:
            return {"answer": "Sem evidência para os filtros selecionados."}
        x = result.structuredContent
        return {
            "answer": x["answer"],
            "evidence": x["evidence"] + " · " + ", ".join(x["periods"]),
        }


flow = StateGraph(State)
flow.add_node("router", router)
flow.add_node("interpret", interpret)
flow.add_edge("interpret", END)
flow.add_edge(START, "router")
for tool in TOOLS:
    flow.add_node(tool, specialist)
    flow.add_edge(tool, "interpret")
flow.add_conditional_edges(
    "router", lambda s: s["tool"], {**{t: t for t in TOOLS}, "stop": END}
)
graph = flow.compile()


async def ask(question, provider="", service=""):
    return await asyncio.wait_for(
        graph.ainvoke({"question": question, "provider": provider, "service": service}),
        25,
    )
