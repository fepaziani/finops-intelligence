"""Fit retrospective, provider-specific isolation forests on a temporal split."""

import json
import math
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from sklearn.ensemble import IsolationForest


def detect(days):
    providers = defaultdict(list)
    for row in days:
        providers[row["provider"]].append(row)
    alerts = []
    coverage = {}
    for provider, series in providers.items():
        dates = sorted({r["day"] for r in series})
        cutoff = dates[9] if len(dates) > 10 else None
        train = []
        test = []
        for r in series:
            ref = r["previous_week"]
            if ref is None or ref <= 0 or cutoff is None:
                continue
            cost = float(r["cost"])
            delta = cost - float(ref)
            x = [
                math.log1p(cost),
                math.log1p(float(ref)),
                math.log((cost + 1) / (float(ref) + 1)),
                math.log1p(abs(delta)),
            ]
            if r["day"] <= cutoff:
                train.append(x)
            else:
                test.append((r, x))
        coverage[provider] = {
            "days": len(dates),
            "cut": str(cutoff) if cutoff else None,
            "train": len(train),
            "tested": len(test),
        }
        if len(train) < 30 or not test:
            continue
        model = IsolationForest(
            contamination=0.04, random_state=42, n_estimators=150, n_jobs=1
        ).fit(train)
        scores = model.decision_function([x for r, x in test])
        for (r, x), s in zip(test, scores, strict=True):
            if s >= 0:
                continue
            gap = r["cost"] - r["previous_week"]
            alerts.append(
                {
                    **r,
                    "delta": gap,
                    "score": round(-float(s), 6),
                    "severity": "Alta"
                    if abs(gap) >= 100
                    else "Média"
                    if abs(gap) >= 10
                    else "Baixa",
                }
            )
    return sorted(alerts, key=lambda a: -abs(a["delta"])), coverage


def export(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    return obj.isoformat()


def publish():
    with psycopg.connect(row_factory=dict_row) as conn:
        daily = conn.execute(
            "select * from daily order by provider,day,service,category"
        ).fetchall()
        days = conn.execute(
            "select * from service_days order by provider,day,service"
        ).fetchall()
        pareto = conn.execute(
            "select * from pareto order by provider,position"
        ).fetchall()
    alerts, coverage = detect(days)
    print(len(alerts), coverage)
    out = Path("out")
    out.mkdir(exist_ok=True)
    content = {"daily": daily, "alerts": alerts, "coverage": coverage, "pareto": pareto}
    text = json.dumps(
        content,
        default=export,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("<", r"\u003c")
    (out / "snapshot.json").write_text(text)
    if Path("web/index.html").exists():
        html = Path("web/index.html").read_text().replace("/*DATA*/", text)
        (out / "FinOps-Intelligence.html").write_text(html)


if __name__ == "__main__":
    publish()
