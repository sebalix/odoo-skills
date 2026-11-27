# Per-Module Audit Task

Self-contained task handed to one subagent per module: the subagent runs
in its own context, so this template must be enough for it to work. The
orchestrator fills the Context block, spawns the subagent, and collects
only the Result — orchestration rules (order, at most 4 subagents in
parallel, who writes what) live in the skill workflow.

## Context (filled by the orchestrator)

- Module: `<name>`
- Path: `<module directory found by the inventory>`
- Report to write: `odoo-audit/<Group>/<module>.md`
- Origin / upstream:
- Project Odoo version:
- Target Odoo version: <next version to assess the migration against>
- Availability: <`1`/`0` values for 18.0/19.0/20.0 from the inventory
  CSV, plus the comment if it adds context>
- PR: <last open (or closed-unmerged) migration PR for a version not
  yet available, formatted `<version>: <url>`, or empty>
- LOC: <python / xml / js / css from the inventory CSV>
- MCA coverage: <"check at runtime", or the upstream URL and scanned
  source/target versions>
- Skill locations: odoo-audit `<path>`, odoo-knowledge `<path>`

## Task

1. Read the module report template
   `<odoo-audit>/references/module-report-template.md` — the report
   follows it; the `<Group>` folder is given in the Context.
2. Read the odoo-knowledge references for every area below — all
   under `<odoo-knowledge>/references/` — plus the target version
   file (`versions/<target>.md`) and every intermediate
   `versions/*.md` between the project and target versions (for cumulative
   code deltas only, not as intermediate deployment targets), then
   `migrations/common-patterns.md` and `migration-scripts.md`:

   - Module structure & dependencies — `module-structure.md`
   - Models & ORM — `orm.md`
   - Views (xml, qweb) — `views.md`
   - Security — `security.md`
   - Data files — `data.md`
   - Tests — `testing.md`

3. Determine and state the disposition before estimating: **port**,
   **merge**, **replace**, **drop** or **keep**. Check whether target core
   or a successor already provides the feature, whether an OCA/upstream
   module in the same domain is a candidate, whether the module owns
   fields, models, tables or data that must survive, and whether a shim is
   required. Decide explicitly whether optional custom switches/settings
   are retained. For a drop with no local state and no shim, record 0
   effort and the replacement reason; if data must be migrated first,
   budget that migration. Check test coverage too: missing tests are not a
   discount; budget tests for behavior that changes or is rewritten,
   especially after a model/API replacement.
4. Audit the module area by area: sweep its code for the patterns each
   reference flags and judge every hit against its rules — a hit is not
   a finding by itself; the rules say what makes it one. The audit is
   complete when every area has been swept and every hit judged. Skip
   style issues a linter would catch. Separate **mechanical/toolable**
   changes and **minor one-to-one adaptations** (`attrs=`, `<tree>`,
   `t-esc`, `groups_id`, `ir.access.csv`, `self._cr`/`_uid`/`_context`,
   UoM/float helpers, `_sql_constraints`, `name_get`, `user_has_groups`,
   hook signatures, `res.config` getters, one-to-one field/method
   renames, **framework/base-class data-model changes**
   (`ir.model.access`/`ir.rule` → `ir.access` and `ir.access.csv`,
   `ir.cron` `numbercall`/`doall`, `res.groups.category_id` →
   `privilege_id` when the standard mapping applies), **base API
   renames** (`Warning` → `UserError`/`ValidationError`, `SUPERUSER_ID`
   import, `fields.datetime`, `@api.model create`), view
   xpath/anchor/sequence changes, settings-view markup, menu/action
   xmlids, asset declarations, test/demo fixture mechanics) from
   **semantic** breaks: record the former with counts in the report's
   Mechanical migration notes, and do not count them in the effort.
   Keep only the semantic part as a blocker when the change loses
   behavior (e.g. an ACL override that removed `unlink`/`write`, a
   `Warning` used as a non-blocking dialog, a cron code update requiring
   a migration script).
   Before leaving the module-structure area, run a dependency-by-dependency
   check: for every `depends` entry name the direct resource used (model or
   field inheritance, view XMLID/`inherit_id`, ACL/security group, data
   XMLID, method or override, asset, controller, test fixture). A dependency
   with no direct resource is an unused dependency (`**Should-fix**`, or
   `**Nit**` if harmless); a dependency kept only for suite/view ordering is
   documented as ordering, not as usage. A used resource whose defining
   module is only transitive is a missing direct dependency
   (`**Should-fix**`), e.g. `mail.template` → `mail`. This is manifest
   cleanup, not migration effort; record it in Bad points, and do not change
   the inventory `dependencies`/`dep_lvl` until the manifest is changed.
5. Assess the upgrade readiness: check the module against the target
   version's breaks, and confirm or correct the semantic effort from the
   Context following the migration effort rubric in
   `<odoo-audit>/references/module-inventory.md`. Apply the thin-override
   flat rule and dependency-port ownership from the rubric; do not apply
   the version-distance multiplier to a thin override. If a PR is provided,
   fetch/read it and use it as the starting point: check whether it
   applies cleanly to the target, note review comments/CI, and state
   whether the audit recommends starting from it or from the last stable
   branch version. Compare the target-version `depends` with the
   inventory and report any new non-core dependency; the orchestrator
   adds the `New - required by ...` row. For an App Store-only module
   with no target manifest, read the target version's Community Apps
   Dependencies on its listing (modules or themes catalog) and report
   those new non-core dependencies too. The mechanical sweep is global
   and already excluded from the per-module effort. When the `odoo-mca`
   tools are available and cover the module, follow
   `<odoo-audit>/references/mca.md` for model-level evidence only:
   confirmed model renames/moves and model removals for each crossed
   version, reported only where the local code references or extends the
   model. Do not query fields, methods or data records. If the module is
   not covered, keep the local assessment and skip only the MCA evidence.
6. Create the report's parent directory if it does not exist, then
   write the report to the path given in the Context: findings with
   `file:line` evidence and exact labels — `**Blocker**`,
   `**Should-fix**`, `**Nit**` (no High/Medium/Low or Major); the
   semantic effort estimate and its drivers close the Blocking points,
   consistent with the CSV values above and equal to the driver sum;
   state the excluded work (dependency port, mechanical sweep,
   pre-existing fixes). Blocking points contains only design or
   behavioural breaks as defined in the report template: move one-to-one
   renames, view xpath/anchor/sequence changes, settings-view rewrites,
   menu/action xmlids, asset declarations and test/demo fixture mechanics
   to the Mechanical migration notes, and drop "Checked, not an issue" or
   model-evidence bullets. Do not edit the README,
   `dependencies.md`, `external-audit.md`, `external-sources.csv` or
   global totals; the orchestrator reconciles those once after all
   modules.

## Result (return this, and only this)

- Disposition: port / merge / replace / drop / keep.
- Counts: X blockers, Y should-fix, Z nits.
- Effort: N d semantic to the target version — drivers in one line;
  mechanical sweep excluded; dependency port charged to its own row;
  pre-existing fixes excluded.
- Port starting point: PR `<version>: <url>` and whether it applies
  cleanly, or the last stable branch version if no PR.
- New dependencies: non-core target-version dependencies absent from the
  inventory, with their requirer; or None.
- Top blockers: up to 3, one line each (`file:line` + issue).
- Notable patterns: findings likely shared with other modules (e.g.
  a `read_group` override, a legacy JS patch, the same ACL pattern), one
  line each.
- CSV corrections: any Context value the audit contradicts (effort,
  availability, PR, LOC) with the corrected value.

## Constraints

- Write only the report file named in the Context — never the CSV, the
  global report, `dependencies.md`, `external-audit.md`,
  `external-sources.csv`, another module's file, or the audited code
  itself.
- Use the MCA read-only: never create, update or delete timelines.
- Keep the report tool-agnostic: never name the MCA, its tools or the
  audit skill's MCA reference; cite the upstream module, model, version
  and source URL instead.
- Keep the final answer to the Result section: the orchestrator merges
  one per module into the CSV and the global report.
