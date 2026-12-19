from pathlib import Path

import duckdb


def aggregate():
    con = duckdb.connect()
    con.execute(
        "SET threads=4; SET memory_limit='2800MB'; SET preserve_insertion_order=false"
    )
    con.execute(
        "CREATE VIEW bill AS SELECT * FROM read_parquet('data/billing.parquet')"
    )
    n, ids, unknown, null_cost, usd = con.execute(
        """select count(*),count(distinct line_id),count(*) filter(where currency is distinct from 'USD'), count(*)-count(billed), sum(billed) filter(where currency='USD') from bill"""
    ).fetchone()
    if (n, ids, unknown, null_cost) != (5488359, 5488359, 227, 0):
        raise ValueError("Unexpected coverage")
    con.execute("create temp table daily as " + Path("sql/daily.sql").read_text())
    result = con.execute(
        "select sum(entries),sum(billed),sum(repeats),sum(exposure),sum(excess),sum(unused_cost),sum(positive_use),sum(missing_tags),sum(zero_effective) from daily"
    ).fetchone()
    if result[:2] != (n - unknown, usd):
        raise ValueError("Unreconciled totals")
    print(result)
    con.execute("copy daily to 'data/daily.csv' (header, format csv)")
    con.execute(
        "copy (select provider,currency,day,count(*) as entries,sum(billed) as billed from bill where currency is distinct from 'USD' group by all order by day) to 'data/excluded.csv' (header, format csv)"
    )


if __name__ == "__main__":
    aggregate()
