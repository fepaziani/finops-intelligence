select md5(json_build_array(provider,day,service,category)::text) as row_key,
       b.*, billed-usage_cost-credit-adjustment as other_charges,
       matched_list-matched_contract as price_gap
from {{ source('raw','billing_daily') }} b
