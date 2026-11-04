# Claims ledger

Generated 2026-11-04 from the repo's own README and CI-checked Results section.

| Claim | Tag | Evidence |
|---|---|---|
| Rolling 1-day VaR/ES, 3 methods (historical sim, parametric normal, MC normal), backtested with Kupiec and Basel traffic-light zones | Demonstrated | `outputs/summary.json`, Results section rendered by `report.py` |
| Results section is CI-verified to match committed outputs (`report.py --check`) | Demonstrated | CI badge, README "Run" section |
| Unit + integration tests on seeded synthetic data, Postgres 16, Python 3.12/3.14 | Demonstrated | CI config |
| Numbers depend on marketdata-lakehouse's live gold layer; not reproducible from a fresh clone alone | Explicitly disclosed — not an overclaim | README "Without the lakehouse" section |
| "Not a production risk system, no connection to any employer/vendor/product" | Already in README — correctly hedged | — |

## Action
No overclaim found. README is already explicit about what depends on an external database and what a fresh clone can/can't reproduce.
