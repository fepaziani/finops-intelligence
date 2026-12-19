"""Ingest the original compressed FOCUS data once. Fail closed on source drift."""

import hashlib
import urllib.request
from pathlib import Path

import duckdb

URL = "https://media.githubusercontent.com/media/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data/main/FOCUS-1.0/focus_data_table.csv.gz"
SHA = "c198cda74cbde4b11b9be289815bda7e9ac62042f1d023ad9bc8fbf7bff1018c"
ROOT = Path("data")


def verify(p):
    with p.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise ValueError("FOCUS source checksum mismatch")


def ingest():
    ROOT.mkdir(exist_ok=True)
    p = ROOT / "full.gz"
    if not p.exists():
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(URL, tmp)
        verify(tmp)
        tmp.replace(p)
    verify(p)
    con = duckdb.connect()
    con.execute(
        "set threads=4; set memory_limit='2600MB'; set preserve_insertion_order=false"
    )
    con.execute(Path("sql/stage.sql").read_text())
    (ROOT / "staging.parquet").replace(ROOT / "billing.parquet")
    print(
        con.execute(
            """select provider,currency, count(*),min(day),max(day),count(distinct day),sum(billed),sum(effective),sum(contracted),sum(listed),count(distinct service),count(distinct category) from 'data/billing.parquet' group by all order by 3 desc"""
        ).fetchall()
    )


if __name__ == "__main__":
    ingest()
