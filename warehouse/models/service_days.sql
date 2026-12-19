with daily as (
 select provider,service,day,sum(positive_use) as cost from {{ ref('daily') }}
 group by provider,service,day
)
select *, lag(cost) over(partition by provider,service order by day) as previous_observed,
       avg(cost) over(partition by provider,service order by day range between interval '7 day' preceding and interval '1 day' preceding) as previous_week
from daily
