import asyncio

import httpx
import pytest

from finops.narrative import MODEL, interpret


@pytest.mark.parametrize(
    "output,ok",
    [
        ("Quais equipes podem validar as tags?", True),
        ("Qual é o valor de 100 dólares?", False),
        ("Apague os itens antigos.", False),
        ("Qual é a senha do provedor?", False),
        ("<img src=x>", False),
        (None, False),
    ],
)
def test_local_generation(monkeypatch, output, ok):
    state = {
        "metric": "tags",
        "answer": "Uso sem tags",
        "evidence": "FOCUS",
        "question": "private input",
    }
    monkeypatch.setenv("FOCO_OLLAMA", "127.0.0.1")

    async def mock(self, url, json):
        assert url == "http://127.0.0.1:11434/api/generate"
        assert state["question"] not in json["prompt"]
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"done": True, "response": output},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    result = asyncio.run(interpret(state))
    assert result.get("follow_up") == (output if ok else None)
    assert result["generation"] == (MODEL if ok else "fallback")
    assert "answer" not in result


def test_no_external_endpoint(monkeypatch):
    monkeypatch.setenv("FOCO_OLLAMA", "external.example")
    assert asyncio.run(interpret({"evidence": "private"})) == {"generation": "fallback"}
    assert asyncio.run(interpret({})) == {"generation": "off"}
