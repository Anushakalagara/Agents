# Data Pipeline Failure Runbook

## Common Symptoms
- ETL jobs miss their expected SLA.
- Warehouse tables stop updating.
- Support tickets mention stale dashboards, missing reports, or delayed exports.

## Triage Steps
1. Identify the first failed task and capture the exact error message.
2. Check whether an upstream extract, secret rotation, or schema change happened recently.
3. Validate warehouse freshness timestamps and failed partition loads.
4. Retry from the latest idempotent checkpoint instead of rerunning the full pipeline.
5. Notify downstream analytics or finance teams if business reporting is stale.

## Severity Guidance
- Treat as high severity when finance, compliance, or executive reporting is blocked.
- Treat as medium severity when only internal dashboards are delayed and a workaround exists.
