# T10b2–b6 — remaining physical facts (implementation candidate)

Prerequisite: T09 DONE, T10a PASS, T10b1 PASS, same binding. Run from repository root on feature/v3-1-t07:

```powershell
$env:PYTHONUTF8='1'
.\.venv\Scripts\python.exe -B scripts/v31/run_remaining_facts.py
```

No T09 or dimension rebuild. Only new files; existing code/SQL remain unchanged. The runner holds the existing T09 lock and shared RawWriter lock, verifies the official binding, existing dimensions and hub visit, runs one dbt projection and its tests, loads physical table with PK/UQ/FKs under transaction and verifies catalog and content before publishing. It stops at first failure; logs under `logs/t10_remaining/<run>/<fact>/`. A restart reuses matching successful evidence + physical publication and projection checks; a changed upstream rebuild triggers downstream rebuild. Do not run other pipeline stages concurrently. Do not delete or reset tables on failure.

Expected grain counts based on T09, not measured runtime: task 684254, trip 119294, shift 36257, shipment 183434, hub daily 2924. Existing hub visit 263751. 42 new FKs (48 total including hub visit). Tests in this package are projection-level, not final T10c/T12 acceptance.

Implementation notes: task source identifiers and scope_trip_id/scope_shift_id distinguish the confirmed linkage from a candidate scope inferred through the source stop only to mark potentially incomplete trip/shift measurements; the scope is not a recovered source field. Missing employee linkage does not erase known recorded hours; excludes productivity sample. Transfer capacity once per trip only; direction on task, not trip. Hub daily uses end-of-day deltas (timestamps before next midnight); known subtotal excludes uncertain visits, does not represent complete inventory. Following T09's conservative impact contract, unknown OUT affects its hub from verified IN until cutoff; totals for affected days NULL, not zero. Unsorted/ready balances measured independently from sort requests and effective ready. Inbound/outbound count confirmed endpoints only (affected days flagged); do not present as complete where coverage missing. No stock sums over dates. Shipment dwell requires a closed outcome and matched count of initial, transfer-in and reentry visits with all dwell valid and non-overlapping; final integrated chain and coverage checks still required in T10c/T12. Unknown source pickup link prevents claiming complete shipment dwell. Report unknown dates separately rather than forcing a cohort. Use same set of shifts for numerator and denominator. Diagnostic sums in evidence are not dashboard KPI definitions.

Static checks performed: Python/Jinja syntax, projection aliases/DDL contract order, FK declarations and paths. SQL Server/dbt runtime not available in the author environment; this is not a PASS claim. On failure send last terminal output and JSON/log from failing stage. T10c remains pending even if all five pass. Do not mark T10 DONE or proceed to T11 until final integrated acceptance.
