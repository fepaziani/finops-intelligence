COPY (
 SELECT ProviderName AS provider, BillingCurrency AS currency, ChargePeriodStart::DATE AS day,
   coalesce(ServiceName,'Unspecified') AS service, coalesce(ServiceCategory,'Unspecified') AS category,
   coalesce(RegionId,RegionName,'Unspecified') AS region,
   ChargeCategory AS kind, Id AS line_id, BillingPeriodStart::DATE AS period_start,
   BilledCost::DECIMAL(28,11) AS billed, EffectiveCost::DECIMAL(28,11) AS effective,
   ContractedCost::DECIMAL(28,11) AS contracted, ListCost::DECIMAL(28,11) AS listed,
   coalesce(trim(Tags),'') IN ('','{}','[]','null') AS untagged,
   CommitmentDiscountStatus AS commitment,
   ResourceId IS NOT NULL AND SkuId IS NOT NULL AS identifiable,
   hash(BillingAccountId,SubAccountId,ResourceId,SkuId,SkuPriceId,ChargePeriodStart,
        ChargePeriodEnd,ChargeCategory,ChargeDescription,ConsumedQuantity,ConsumedUnit,
        PricingQuantity,PricingUnit,BilledCost,ChargeClass,Tags) AS signature
 FROM read_csv('data/full.gz',header=true,all_varchar=true,nullstr='NULL',compression='gzip',
     delim=',',quote='"',escape='"',auto_detect=true,ignore_errors=false)
) TO 'data/staging.parquet' (FORMAT parquet, COMPRESSION zstd);
