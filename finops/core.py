import json
from collections import defaultdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path


@lru_cache
def data():
    return json.loads(Path("out/snapshot.json").read_text(), parse_float=Decimal)


def select(provider="", service=""):
    d = data()

    def matches(r):
        return (not provider or r["provider"] == provider) and (
            not service or r["service"] == service
        )

    rows = list(filter(matches, d["daily"]))
    if not rows:
        raise ValueError("Seleção sem registros")
    return rows, list(filter(matches, d["alerts"]))


def total(rows, key):
    valid = [r[key] for r in rows if r[key] is not None]
    return sum(valid) if valid else None


def rank(rows, key="positive_use"):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["provider"], r["service"])].append(r)
    return sorted(
        [(p, s, total(g, key)) for (p, s), g in groups.items()], key=lambda x: -x[2]
    )


def money(x):
    if x is None:
        return "N/D"
    return "US$ " + format(x, ",.2f").translate(str.maketrans(",.", ".,"))


RULES = {
    "exposure": "Assinatura repetida",
    "excess": "Acima do contratado",
    "zero_effective": "Custo efetivo zerado",
    "adjustments": "Ajustes",
    "credit": "Crédito",
    "unused_items": "Compromisso não usado",
}


def issues(rows):
    for row in rows:
        for key, label in RULES.items():
            if row[key]:
                yield {
                    "id": row["row_key"] + "-" + key,
                    "motivo": label,
                    "indicador": key,
                    "valor": row[key],
                    **{k: row[k] for k in ("provider", "service", "day", "category")},
                }
