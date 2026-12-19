"""Read-only MCP tools. No user-provided SQL."""

from mcp.server.fastmcp import FastMCP

from .core import money, rank, select, total

server = FastMCP("focus")


def evidence(intent, provider="", service=""):
    rows, alerts = select(provider, service)

    def m(key):
        return money(total(rows, key))

    if intent == "ranking":
        answer = "Maiores consumos positivos em USD · " + " | ".join(
            f"{p} / {s}: {money(v)}" for p, s, v in rank(rows)[:5]
        )
        fields = "positive_use"
    elif intent == "descontos":
        answer = (
            f"Nos itens com ambos os preços positivos, lista {m('matched_list')} e contrato {m('matched_contract')}. Diferença {m('price_gap')}. Não representa economia realizada."
            if total(rows, "matched_list")
            else "Sem pares de preços válidos para comparar."
        )
        fields = "matched_list, matched_contract"
    elif intent == "auditoria":
        answer = f"{total(rows, 'repeats')} repetições candidatas e {total(rows, 'zero_effective')} registros de uso positivo com custo efetivo zero. Revise antes de atribuir perda."
        fields = "repeats, zero_effective"
    elif intent == "alertas":
        answer = f"{len(alerts)} alertas. " + (
            " | ".join(
                f"{a['day']} · {a['service']} · desvio {money(a['delta'])}"
                for a in alerts[:3]
            )
            if alerts
            else "Confira cobertura mínima de histórico."
        )
        fields = "Isolation Forest · positive_use, previous_week"
    elif intent == "tags":
        answer = (
            f"Consumo positivo sem tags: {m('missing_tags')} de {m('positive_use')}. Prioridade de classificação: {rank(rows, 'missing_tags')[0][1]}."
            if total(rows, "missing_tags")
            else "Nenhum consumo positivo sem tags neste recorte."
        )
        fields = "missing_tags, positive_use"
    elif intent == "credito":
        answer = f"Créditos {m('credit')} e ajustes líquidos {m('adjustment')}. Faturamento líquido {m('billed')}."
        fields = "credit, adjustment, billed"
    elif intent == "custo":
        answer = f"Faturamento líquido {m('billed')}. Consumo positivo {m('positive_use')}. Custo efetivo informado {m('effective')}."
        fields = "billed, positive_use, effective"
    else:
        raise ValueError("Unknown tool")
    return {
        "answer": answer,
        "evidence": f"FOCUS 1.0 · {provider or 'todos os provedores'} · {service or 'todos os serviços'} · {total(rows, 'entries')} linhas · {fields}",
        "periods": sorted({r["day"][:7] for r in rows}),
    }


@server.tool()
def billing(
    metric: str = "custo", provider: str = "", service: str = ""
) -> dict[str, object]:
    """Aggregate costs, credits and service rankings in USD."""
    if metric not in ("custo", "credito", "ranking"):
        raise ValueError("Unknown metric")
    return evidence(metric, provider, service)


@server.tool()
def audit(
    metric: str = "auditoria", provider: str = "", service: str = ""
) -> dict[str, object]:
    """Inspect duplicates and anomaly evidence."""
    if metric not in ("auditoria", "alertas"):
        raise ValueError("Unknown metric")
    return evidence(metric, provider, service)


@server.tool()
def optimize(
    metric: str = "tags", provider: str = "", service: str = ""
) -> dict[str, object]:
    """Report tags or comparable price gaps, without executing changes."""
    if metric not in ("tags", "descontos"):
        raise ValueError("Unknown metric")
    return evidence(metric, provider, service)


if __name__ == "__main__":
    server.run(transport="stdio")
