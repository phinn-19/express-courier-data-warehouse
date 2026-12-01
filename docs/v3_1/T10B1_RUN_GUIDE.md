# T10b1 — fact_hub_visit

Status: implementation prepared, SQL Server execution pending. T10A PASS was reported by the user; T10 remains IN PROGRESS. This patch adds one of six Facts, not a change to approved T03–T06. No changes to previous files.

Run from D:\ExpressCourierDW on feature/v3-1-t07:

```powershell
$env:PYTHONUTF8='1'
.\.venv\Scripts\python.exe -B scripts/v31/run_hub_visit.py
```

Inputs: published T09 staging, T10A physical dimensions and their matching publication. The runner locks the T09 and Raw writer channels, checks binding, runs one dbt projection and three tests (grain, completeness, measure semantics), then creates/loads the physical fact in a transaction with six trusted enabled FKs, PK and UNIQUE visit_id. No changes to Raw, Staging, dimensions, legacy, or the other five Facts. Collation explicitly BIN2 for strings. Evidence in logs/t10b1/<run>/T10B1_EVIDENCE.json and dbt artifacts. A failure rolls back the physical load; projection may remain. Re-run replaces only this fact, after checking publication; dimension keys remain stable, Fact surrogate keys may change. T10c still needs integration and replay checks.

Grain: one identifiable visit_id from stg_hub_events. All source visits retained; no use of reference_clean in load. The clean reference has 263751 visits (QA only; actual expected rows derived from staging). OPEN requires a valid IN, no OUT event, and evidence of pending sort or outbound work at cutoff; missing/invalid OUT timestamp on an existing event is UNKNOWN, not OPEN. CLOSED requires valid IN/OUT in order. Sort endpoints require same visit, shipment, hub and matching sort-task timestamps. Separate counts of valid component times, full-sort visits and no-sort visits. Unknown state has nullable closed/open flags. Re-entry link issue count is retained for later shipment-chain completeness; an observed valid pair of IN/OUT may still support dwell even if predecessor link is uncertain. For inventory and shipment total, T10b subsequent Facts must use audit.dq_impact and source linkage; do not use state_at_cutoff alone to reconstruct earlier daily inventories. As-of cutoff 2026-01-01 00:00 local business time. No-sorting components are NULL, not zero.

Static checks performed in authoring environment: Python compile, Jinja render with stub source/ref/config, known staging columns/flags and YAML. No live SQL Server or dbt adapter execution here. Do not mark T10B1 PASS until the local runner passes. Do not run T10A again after Fact creation (its preflight deliberately refuses existing Facts).
