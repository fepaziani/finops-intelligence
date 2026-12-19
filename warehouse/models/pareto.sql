with totals as (
 select provider,service,sum(positive_use) as gross_usage,sum(billed) as net_billed
 from {{ ref('daily') }} group by provider,service
), shares as (
 select *, row_number() over (partition by provider order by gross_usage desc,service) as position,
 coalesce(sum(gross_usage) over(partition by provider order by gross_usage desc,service rows between unbounded preceding and 1 preceding),0)
 /nullif(sum(gross_usage) over(partition by provider),0) as preceding_share from totals
)
select *,case when preceding_share<.80 then 'A' when preceding_share<.95 then 'B' else 'C' end as abc from shares
