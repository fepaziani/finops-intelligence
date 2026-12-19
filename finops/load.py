from pathlib import Path

import psycopg


def load():
    with psycopg.connect() as con:
        con.execute(Path("sql/schema.sql").read_text())
        con.execute("TRUNCATE billing_daily")
        with con.cursor().copy(
            "COPY billing_daily FROM STDIN (FORMAT csv, HEADER true)"
        ) as stream:
            stream.write(Path("data/daily.csv").read_bytes())
        rows, total = con.execute(
            "select sum(entries),sum(billed) from billing_daily"
        ).fetchone()
        if int(rows) != 5488132 or str(total) != "103121.71404690744":
            raise ValueError("Unreconciled ledger")
        print(rows, total)


if __name__ == "__main__":
    load()
