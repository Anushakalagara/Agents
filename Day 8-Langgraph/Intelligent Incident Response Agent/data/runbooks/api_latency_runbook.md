# API Latency and Timeout Runbook

## Trigger Conditions
- P95 latency rises above 2.5 seconds for 10 minutes.
- HTTP 504 or upstream timeout errors increase above baseline.
- Support or ops teams report slow dashboards or failed workflows.

## Triage Steps
1. Confirm whether the issue is isolated to one region, cluster, or dependency.
2. Compare current latency graphs with the last successful deploy window.
3. Inspect downstream dependencies for saturation, pool exhaustion, or rate limiting.
4. Review gateway timeout thresholds and recent infrastructure changes.
5. If one dependency is failing, degrade gracefully or route around it if supported.

## Recovery Guidance
- Roll back the latest deploy if the incident lines up with a recent release.
- Restart only affected workers when there is clear memory pressure or stuck connections.
- Post an internal ops update every 30 minutes until error rates normalize.
