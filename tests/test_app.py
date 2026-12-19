from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from finops.api import app
from finops.copilot import classify
from finops.core import data

client = TestClient(app)


@pytest.mark.parametrize(
    "q,topic",
    [
        ("Quanto está sem tags?", "tags"),
        ("Quanto economizamos?", "descontos"),
        ("Qual o custo total?", "custo"),
        ("Quais são os maiores serviços?", "ranking"),
        ("Créditos", "credito"),
        ("Picos de custo", "alertas"),
        ("Faturas duplicadas", "auditoria"),
        ("Previsão amanhã", None),
    ],
)
def test_classification(q, topic):
    assert classify(q) == topic


def test_totals():
    r = client.get("/api/summary").json()
    assert int(r["entries"]) == 5488132
    assert round(float(r["billed"]), 2) == 103121.71
    assert r["alerts"] == 70
    assert client.get("/api/summary?provider=Unknown").status_code == 404
    assert all(
        a["day"] > data()["coverage"][a["provider"]]["cut"] for a in data()["alerts"]
    )
    assert data()["coverage"]["Google Cloud"]["tested"] == 0


def test_copilot():
    r = client.post("/api/ask", json={"question": "Quanto está sem tags?"}).json()
    assert r["tool"] == "optimize" and "49.129,44" in r["answer"], r


def test_history():
    case = client.get("/api/issues").json()[0]
    event = {
        "case_id": case["id"],
        "actor": "Tester",
        "note": "Integration test",
        "decision": "investigar",
    }
    for state in ("investigar", "pendente"):
        assert (
            client.post("/api/reviews", json={**event, "decision": state}).status_code
            == 201
        )
    assert [e["decision"] for e in client.get("/api/reviews").json()[-2:]] == [
        "investigar",
        "pendente",
    ]
    assert (
        client.post("/api/reviews", json={**event, "case_id": "unknown"}).status_code
        == 404
    )
    assert client.post("/api/reviews", json={**event, "actor": " "}).status_code == 422


def test_downloads():
    assert client.get("/api/report/pdf").content.startswith(b"%PDF")
    assert (
        len(
            load_workbook(
                BytesIO(client.get("/api/report/xlsx").content), read_only=True
            ).sheetnames
        )
        >= 5
    )
