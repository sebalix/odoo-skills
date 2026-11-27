---
name: odoo-audit
description: Perform a systematic audit of an Odoo project or module set — architecture, security, data model, performance, and upgrade readiness. Use when asked to audit, assess, or run a health check on an Odoo codebase. For reviewing a single change or PR, use the odoo-review skill instead.
compatibility: Requires the odoo-knowledge skill. Uses subagents when available (up to 4 in parallel); falls back to sequential inline audits otherwise. Uses the odoo-mca MCP server read-only when available.
metadata:
  requires-skills: odoo-knowledge
  optional-mcp: odoo-mca
  max-concurrency: "4"
  recommended-subagent: odoo-auditor
---

## Workflow

1. **Inventory**: ask the user for an existing module list (CSV or any
   tabular export) with availability and LOC stats if they have one, then
   complete it following `references/module-inventory.md` (origin and
   upstream detection, module discovery in the directory tree, LOC
   counting, availability resolution, migration effort). When the
   `odoo-mca` MCP server is available, use `references/mca.md` for the
   data it covers; keep the local and GitHub fallbacks for the rest.
   Produce `odoo-audit/module-inventory.csv`, formatted like
   `references/inventory-template.csv`: compact rows (the `dependencies`
   cell may span several lines), `1`/`0` availability per version, the
   last open (or closed-unmerged) migration
   PR for a version not yet available in `pr` (formatted
   `<version>: <url>`), and an exception-only `comment` (no `installed`,
   no availability restatement, no effort rationale). Keep the file
   LibreOffice-compatible: UTF-8, quoted multi-line cells, one fact per
   line, and the file's current row terminator (LibreOffice may save LF;
   do not force CRLF). Record what is custom vs. OCA/standard. Confirm the target version with the user and
   audit that version only. If the target is blocked by dependencies,
   record the blockers and estimate the work to the target; do not
   substitute the highest installable version or add a staged deployment
   unless the user explicitly asks for one. After the inventory, run
   the new-dependency scan (see `references/module-inventory.md`):
   compare each target-version manifest with the installed set and add
   new non-core dependencies with `New - required by module X`.
2. Load the `odoo-knowledge` skill — its routing table maps audit areas
   to reference files; the per-module task points each subagent at them
   (see `references/subagent-task.md`). Fallback only (no subagent
   capability, see step 3): read each area reference once before the
   loop.
3. **Per-module audits through subagents**: create the deliverable tree
   (`odoo-audit/` with the `OCA/`, `Others/`, `Specific/` folders) and
   prepare the work list from the CSV, in CSV order:

   - `odoo-core` and `odoo-enterprise` modules are skipped — standard
     code, local modifications are flagged in the CSV `comment`
     instead; no file is written for them.
   - Modules with a `1` in the target-version column and no exception
     comment are not audited — no migration work, they track upstream
     (especially most OCA modules, usually already ported); write their
     stub report yourself following
     `references/module-report-template.md` and move on.
   - Installed modules on disk with a `0` (custom, to migrate, or
     removed/replaced with a successor) are audited — they have port,
     removal or replacement work.
   - External modules with a local patch, a fork or vendor-owned code are
     audited and get a report in `OCA/` or `Others/`, even when the
     project code is not on disk. Clean external modules track upstream
     and get no report.
   - Modules marked `not installed` in the CSV are inventoried but not
     audited.
   - Rows with `New - required by ...` are dependency rows, not installed
     modules; no report is written unless the dependency is project-owned
     and on disk.
   - Modules with a `1` but an exception comment (local modifications,
     PR, `renamed to` or `replaced by`) are audited — they have merge,
     rename or replacement work.

   Then spawn one subagent per audited module using the **`odoo-auditor`**
   agent profile if configured in the environment (falling back to a default
   general-purpose subagent with a fast/mid-tier model if not defined), each
   running the task template `references/subagent-task.md` filled with the
   module's Context, including its `pr` starting point — at most **4 running
   concurrently**: launch a new one as each finishes, never two on the same
   module. Each subagent writes
   its own module report `odoo-audit/<Group>/<module>.md` (`OCA` for
   origin `oca`, `Others` for `third-party`, `Specific` for `custom`)
   and returns a short summary. Fallback without subagent capability:
   audit the modules inline, one at a time, following the same task
   template.
4. **Consolidation**: apply each returned summary yourself — update the
   CSV rows (semantic effort, PR, comment, corrections); subagents
   never touch the CSV. Record the disposition in the module report; a
   drop/replace-by-core module with no local state and no shim is 0 days,
   not a port. Keep the effort rationale in the module report; do not copy
   it into the CSV `comment`. When the user confirms an effort override,
   apply it to both the CSV and the module report and rebalance the driver
   lines. **Per-module outputs:** the module's row in
   `module-inventory.csv` (written by the orchestrator) and its module
   report (written by the subagent). **Consolidation-only outputs:**
   `README.md`, `dependencies.md`, `external-audit.md`,
   `external-sources.csv`, and every aggregate count/effort — do not touch
   them until the whole module set is finished. Reconcile those global
   documents once at that point; keep the mechanical sweep separate from
   the per-module semantic days.
5. **Report**: produce the global report `odoo-audit/README.md` following
   `references/report-template.md` — facts and figures only: a stable
   key-figures table, the module index and the deliverables. No overall
   assessment, subjective narrative or per-module effort. Do not put
   external readiness, PR counts, migrated-module counts or external
   effort in the README: they change on every upstream PR and belong to
   `dependencies.md`. Produce the optional `dependencies.md` following
   `references/dependencies.md` when the project has installed external
   modules or new target-version dependencies; that appendix owns the
   external workstream figures and is not repeated elsewhere.

## Optional MCA

When the `odoo-mca` MCP server is available, read `references/mca.md`
and use it read-only. It speeds up the inventory (availability,
dependency LOC, upstream details) and grounds the model-level upgrade
analysis. It is optional: every step keeps a fallback, and the audit
never creates or updates MCA timelines. If the user explicitly asks to
record a replacement in the MCA, use the separate `odoo-mca-timelines`
skill; keep timeline curation out of the audit deliverables. Keep the
audit deliverables tool-agnostic — do not mention the MCA in the reports.

## Deliverables

All deliverables live under `odoo-audit/` in the audited project:

```text
odoo-audit/
├── README.md              facts/figures report + module index
├── module-inventory.csv   one row per module, built at step 1
├── dependencies.md        optional external/new dependency readiness
├── external-sources.csv   optional source reconciliation (multi-source projects)
├── external-audit.md      optional fork/local-delta/port analysis
├── OCA/                   one <module>.md per `oca` module
├── Others/                one <module>.md per `third-party` module
└── Specific/              one <module>.md per `custom` module
```

- `module-inventory.csv` — one row per module, sorted by origin then
  upstream, with LOC stats, `1`/`0` availability, the last open (or
  closed-unmerged) migration PR for a version not yet available,
  exception-only comments and semantic migration effort. Flat CSV,
  imports directly into Google Sheets; built at step 1.
- Module reports — one short markdown file per module (step 3): written
  by the module's subagent, or a stub by the orchestrator for modules
  tracking upstream.
- The global report — markdown following `references/report-template.md`,
  imports into Google Docs; facts and figures only, no subjective
  assessment. External readiness lives in `dependencies.md`.
- `dependencies.md` — optional; installed external modules and new
  target-version dependencies, with availability, PRs and the port gate.
  Clean external/new dependency rows do not get module reports; external
  modules with a local patch/fork/vendor origin do.
- `external-sources.csv` — optional; one row per installed external module
  for multi-source projects: authoritative source path/commit, duplicate
  candidates, local-patch status and `unverified` markers.
- `external-audit.md` — optional; source inventory, duplicate decisions,
  local deltas/obsolete forks and the external port workstream.

## Before delivery

- CSV header exactly matches `references/inventory-template.csv`; no
  `summary` column.
- Version columns contain only `0`/`1`; `pr` cells are
  `<version>: <url>` or empty.
- `comment` is exception-only, empty by default, one fact per line: no
  negative non-findings (`no OCA equivalent`, `no upstream`, `keep custom`)
  and no semicolon-separated prose. New dependencies start with
  `New - required by`.
- Every project module with `migration_effort_days = 0` states its
  disposition in the report and justifies it (dropped, replaced by core,
  or no target work). If manifest/test cleanup or a shim is still needed,
  it is not a 0-day drop.
- Missing tests are not a discount: a module with no test suite still
  needs tests for changed behavior, especially after a model/API rewrite.
- No dependency port is counted twice: a thin override's parent port belongs
  to the parent row, not to the custom module. The module report states the
  driver sum (equal to the CSV effort) and explicitly lists the excluded
  work (dependency port, mechanical sweep, pre-existing fixes).
- Every audited module's manifest dependencies were checked against direct
  resource usage: unused dependencies and missing direct dependencies are in
  Bad points, and the CSV dependency graph still reflects the actual
  manifest (recommended cleanup is not pre-applied to the CSV).
- Framework/base-class changes and one-to-one API renames are in Mechanical
  migration notes, not Blocking points: `ir.model.access`/`ir.rule` →
  `ir.access`, `ir.cron` `numbercall`/`doall`, `Warning` → `UserError`,
  `self._cr`/`_uid`/`_context` → `self.env.*`, `SUPERUSER_ID`, UoM field
  renames, `groups_id`, `attrs=`, `<tree>`. Only a lost behavior, a data
  migration or a changed workflow stays blocking.
- Every installed project module has a report; clean external/new
  dependency rows do not. External modules with a local patch/fork/vendor
  origin get an exception report, not a stub.
- `dependencies.md` availability/PR values match the CSV.
- README is facts/figures only: no overall assessment or subjective
  narrative; module index and links are valid. A stable key-figures table
  is allowed, but no per-module effort and no volatile external readiness,
  PR counts or external effort detail — those live in `dependencies.md`.
  A single labeled consolidated total migration-effort figure is allowed
  when the user asks for it; keep the breakdown and external detail in
  `dependencies.md`.
- No merged PR or PR for an already-available version appears in `pr`.
- The CSV diff touches only the intended rows: preserve the file's current
  row terminators (LibreOffice may have normalized them to LF; do not
  convert back to CRLF) and the line breaks inside multi-line quoted cells.
- User-confirmed effort overrides are in both the CSV and the module
  report, with the driver lines rebalanced.

## Coverage rules

- Do not skip an area or a module because it "looks fine" — assess each
  one explicitly, even if only to record "no findings".
- Prefer evidence (file paths, line numbers) over generalities.
- Distinguish findings in custom code from findings in unmodified
  OCA/standard modules; the latter usually call for an upstream fix or an
  override, not a local patch.
- Unmodified external modules track upstream: record availability and the
  migration PR, do not code-audit them. Forks, vendor code and local
  patches are exception reports.
- Keep new target-version dependencies in the CSV with the
  `New - required by ...` marker; they are dependency rows, not module
  reports unless project-owned and on disk.
