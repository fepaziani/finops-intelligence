-- Duplicate signatures are screening signals. Do not remove them from the invoice.
WITH base AS (
 SELECT *, lower(kind)='usage' AS usage_line
 FROM read_parquet('data/billing.parquet') WHERE currency='USD'
), repeated AS (
 SELECT provider,day,service,category,signature, count(*)-1 AS copies,
        sum(billed)-min(billed) AS exposure, min(line_id) AS example
 FROM base WHERE identifiable AND usage_line AND billed>0
 GROUP BY ALL HAVING count(*)>1
), dup AS (
 SELECT provider,day,service,category,sum(copies)::bigint AS repeats,
 sum(exposure) AS exposure, min(example) as example FROM repeated GROUP BY ALL
), daily AS (
 SELECT provider,day,service,category, count(*) as entries,
 sum(billed) as billed,sum(effective) as effective,sum(contracted) as contracted,sum(listed) as listed,
 sum(if(usage_line,billed,0)) as usage_cost,
 sum(if(usage_line AND billed>0,billed,0)) as positive_use,
 sum(if(usage_line AND untagged AND billed>0,billed,0)) as missing_tags,
 sum(if(kind='Credit',billed,0)) as credit,
 sum(if(kind='Adjustment',billed,0)) as adjustment,
 count(*) filter(where kind='Adjustment') as adjustments,
 count(*) filter(where usage_line AND billed>0 AND effective=0) as zero_effective,
 count(*) filter(where commitment='Unused') as unused_items,
 sum(if(commitment='Unused',effective,0)) as unused_cost,
 sum(if(usage_line AND listed>0 AND contracted>0,listed,0)) as matched_list,
 sum(if(usage_line AND listed>0 AND contracted>0,contracted,0)) as matched_contract,
 sum(if(usage_line AND contracted>0 AND billed>contracted,billed-contracted,0)) as excess,
 min(line_id) filter(where usage_line AND contracted>0 AND billed>contracted) as excess_id,
 min(line_id) filter(where usage_line AND billed>0 AND effective=0) as zero_id
 FROM base GROUP BY ALL
)
SELECT daily.*,coalesce(repeats,0) as repeats,coalesce(exposure,0) as exposure,example
FROM daily LEFT JOIN dup USING (provider,day,service,category)
ORDER BY provider,day,service,category
