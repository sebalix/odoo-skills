# Odoo Project Audit Report

<!-- Facts and figures only. Do not add an overall assessment, subjective
     adjectives or a narrative health statement. Findings live in the
     module reports with file:line evidence; this report aggregates and
     links them. -->

## 1. Key figures

| Item | Value |
| --- | ---: |
| Source version | |
| Target version | |
| Availability recorded | |
| Audit date | |
| Project modules in inventory | |
| Project LOC (Python / XML / JS / CSS) | |
| Project semantic effort to target | |

<!-- Stable project-level figures only. Do not put external module
     readiness, PR counts, migrated-module counts or external effort
     detail here: they change on every upstream PR and belong to
     dependencies.md. A single labeled consolidated total
     migration-effort figure is allowed when the user asks for it; keep
     the breakdown and external detail in dependencies.md. Do not put
     per-module effort here. -->

## 2. Module index

<!-- One row per module, linking its analysis report; per-module detail
     lives in the report. -->

| Module | Analysis |
|--------|----------|

## 3. Deliverables

- `module-inventory.csv` — one row per module: origin, upstream, LOC,
  1/0 availability, last open (or closed-unmerged) migration PR,
  exception-only comment, semantic effort.
- Module reports — one file per audited module under `OCA/`, `Others/`,
  `Specific/`; stub for modules tracking upstream.
- `dependencies.md` — optional; external/new dependency readiness and the
  target gate. This file owns the external figures; do not repeat them in
  this report.
- `external-sources.csv` — optional source reconciliation (multi-source
  projects).
- `external-audit.md` — optional fork/local-delta/port analysis.

<!-- Optional narrative, only when the user explicitly asks. Do not add
     these sections by default:
     - cross-cutting findings;
     - upgrade-readiness narrative;
     - prioritized action plan.
     When requested, add them at the end, keep every item evidence-based
     (file:line), and do not duplicate dependencies.md or per-module
     effort. Facts and evidence only; no overall assessment. -->
