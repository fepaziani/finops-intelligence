CREATE TABLE IF NOT EXISTS billing_daily(
 provider text, day date, service text, category text, entries bigint not null,
 billed numeric not null, effective numeric, contracted numeric, listed numeric,
 usage_cost numeric, positive_use numeric, missing_tags numeric, credit numeric, adjustment numeric,
 adjustments bigint,zero_effective bigint,unused_items bigint,unused_cost numeric,
 matched_list numeric, matched_contract numeric,excess numeric, excess_id text, zero_id text,
 repeats bigint,exposure numeric, example text,PRIMARY KEY(provider,day,service,category)
);
CREATE TABLE IF NOT EXISTS review_events(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 case_id text NOT NULL, actor text NOT NULL, decision text NOT NULL CHECK(decision IN ('investigar','justificado','pendente')),
 note text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
