# Foco · FinOps Intelligence

A local cloud cost investigation workspace for finance and platform teams. Explore a multi-cloud bill, test a savings scenario, inspect unusual activity and record a review decision. The dashboard speaks Brazilian Portuguese and reports in USD.

![Executive view](docs/dashboard.png)

## What to try

1. **Executive dashboard** — filter AWS and select Amazon Elastic Compute Cloud. Reconcile billed amounts, positive usage and credits before comparing services.
2. **Cost optimization** — change the reduction assumption. Check list vs contracted prices only on positive matched pairs. Use untagged consumption to prioritize allocation work.
3. **Financial audit** — inspect a repeated signature, set a status, add a reviewer and a note, then reopen the case. Rules create leads. Humans adjudicate them. The server appends events in PostgreSQL.
4. **Anomaly detection** — select high severity and investigate the AWS EC2 jump on Sep 24. Compare USD 7,836.44 with USD 3,890.62 on average over available observations in the preceding seven calendar days.
5. **Financial copilot** — ask “Quanto está sem tags?” or “Quais são os maiores serviços?”. For service-specific answers use the service filter. The backend routes one intent to a read-only MCP tool and shows the evidence.
6. **Executive reports** — download a filtered two-page PDF or a five-sheet Excel workbook. The workbook exports signals, not reviewer notes.

## Run locally

From this directory with Docker Compose v2, OpenSSL and internet access:

```sh
sh start.sh
```

Open http://127.0.0.1:8000 once the API is ready. The initial load downloads about 496 MB. Allow several GB of free storage and at least 4 GB available RAM. Docker stores the source cache and database in named volumes. Keep the generated .env private. Use docker compose down to stop and preserve the volumes.

For a native run, use Python 3.12 and a **dedicated empty PostgreSQL database**. Set PGHOST, PGUSER, PGPASSWORD, PGDATABASE, and optionally PGPORT. The pipeline replaces billing_daily inside a transaction and retains review_events. The integration tests add review events, so run them on a disposable test database.

```sh
python3.12 -m venv .app
python3.12 -m venv .venv
.app/bin/pip install -r requirements.txt -c runtime.lock -r requirements-test.txt
.venv/bin/pip install -r requirements-dbt.txt -c warehouse.lock
export PATH="$PWD/.app/bin:$PWD/.venv/bin:$PATH"
export DBT_SEND_ANONYMOUS_USAGE_STATS=false
sh run.sh build
python -m pytest -q
python -m playwright install chromium
python tests/ui.py
python -m uvicorn finops.api:app --host 127.0.0.1 --port 8000
```

In another shell with the app environment active, run `python tests/ui.py http://127.0.0.1:8000/` to test the server UI against that test database. API docs are under /docs. The offline artifact out/FinOps-Intelligence.html can also be opened directly. It uses browser storage, local keyword matching and CSV/print export. Offline decisions stay in that browser. PDF and XLSX are also generated under out/ during the build.

## How it works

- DuckDB verifies input coverage and aggregates a checksum-pinned CSV via Parquet. PostgreSQL reconciles the USD ledger. dbt constructs daily, service_days and pareto views. Decimal arithmetic is used for reconciliation. Display and ML use rounded or floating-point values.
- A batch job fits one Isolation Forest per eligible provider. The first ten observed provider dates form the training window. Features include log cost, lagged mean, log ratio and absolute change. Only earlier observations within seven calendar days form the reference. Missing dates are never silently filled. Minimum 30 eligible training rows, 150 estimators, contamination 0.04 and seed 42. Severity depends on absolute USD change. Both increases and decreases can be flagged.
- FastAPI serves a frozen analytical snapshot. LangGraph routes seven intents using patterns and character TF-IDF similarity to three specialist paths (billing, optimization and audit). Start the MCP stdio server independently with `python -m finops.tools` in the project directory after building. The optional Qwen node generates a follow-up question after MCP returns. No arbitrary SQL, autonomous spending changes or API keys. Intent routing may misunderstand free text. Use the evidence fields to verify scope.
- Local single-user demo. Reviewer names are self-declared. No authentication or tamper-proof audit log. Keep the server on loopback. Rebuild and restart after changing inputs.

## Findings and evidence limits

5,488,359 source rows, 227 zero-cost rows without currency quarantined, 5,488,132 USD rows retained. Total billed USD 103,121.71, positive usage USD 193,690.81, credits USD -79,444.09 and untagged positive usage USD 49,129.44. Other charges and adjustments also enter the bill. Do not subtract credits twice.

AWS and Oracle cover September 2024, Microsoft covers Sep 1–19, and Google Cloud covers Mar 20–21. The combined total spans different windows. Google Cloud lacks sufficient training history. Among 1,243 scored service-days there are 70 alerts. No verified incident labels are supplied, so precision, recall and confirmed savings are unknown. Repeated signatures can reflect source anonymization, legitimate line splits or hash collisions. Rules overlap and should never be added together as losses.

## Data attribution

FinOps Foundation / FOCUS contributors, [FOCUS Sample Data 1.0](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data/tree/adbdd17a132984d6e8583c149c236d2199c3f5bc/FOCUS-1.0), anonymized sample under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include projection, currency filtering, aggregation, rule-based screening, modeling and visualization. No endorsement implied. Source SHA-256: c198cda74cbde4b11b9be289815bda7e9ac62042f1d023ad9bc8fbf7bff1018c. If upstream changes, ingestion fails closed. Place the original verified CSV gzip at data/full.gz to reproduce offline with installed dependencies.

## Optional local language model

Run `sh start.sh --ai` to start the same workspace with Ollama and Qwen2.5 0.5B on CPU. Allow additional space for the Ollama image and model download. For native execution with a running local Ollama server, run `ollama pull qwen2.5:0.5b`, then set `FOCO_OLLAMA=127.0.0.1` before launching the API. Use the Copiloto tab. Try “Quanto está sem tags?”.

The graph sends only the selected topic and a truncated computed answer to a local model. It never sends the raw question, credentials or reviewer notes. Generated questions are labeled separately and can be inaccurate. A timeout, invalid response or disabled model leaves all monetary results intact. No model weights are redistributed. See [Qwen2.5](https://ollama.com/library/qwen2.5:0.5b) and [Ollama](https://github.com/ollama/ollama).

## Release checks

The workflow builds the default Docker image, starts a disposable Compose deployment, checks both Compose configurations, runs the financial reconciliation, dbt checks, API and browser tests. The AI profile is optional and tested separately. See [security and attribution notes](docs/release.md).
