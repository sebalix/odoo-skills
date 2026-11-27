# <module>

<!-- Per-module audit report: one file per audited module, written as
     `odoo-audit/<Group>/<module>.md` right after the module audit
     completes. Keep it short — a synthesis, not a full report; the
     global report links it instead of duplicating it. Write "None"
     explicitly in an empty section, never leave it blank. -->

- Origin / upstream:
- Project Odoo version:
- Disposition: <!-- port / merge / replace / drop / keep; for drop,
  name what replaces it -->
- Availability: <!-- 1/0 values from module-inventory.csv for 18.0/19.0/20.0, plus the comment when it adds context -->
- Port starting point: <!-- <version>: <url> and whether it applies, or the last stable branch version if no PR -->
- LOC: <!-- python / xml / js / css from module-inventory.csv -->
- Migration effort: <!-- semantic days to the confirmed target version,
  matches the CSV; includes tests for changed behavior; the mechanical
  sweep is excluded; missing tests are not a discount -->
- Path: <!-- where the module was found on disk -->

## Description

<!-- 2-3 lines: what the module does (manifest `summary`/`description`),
     main models, views and dependencies. No judgement here. -->

## Good points

<!-- What is clean, solid or well-designed: patterns worth keeping, test
     coverage, correct security setup, clean layering. -->

## Bad points

<!-- Quality findings that are NOT migration blockers: should-fix and
     nit findings, maintainability issues, convention violations. Start
     each finding bullet with exactly `**Should-fix**` or `**Nit**` (no
     High/Medium/Low labels). One bullet per finding: the rule violated
     and `file:line` evidence. Record manifest dependency hygiene here:
     unused dependencies and missing direct dependencies
     (`mail.template` → `mail`), with the `depends` line and the resource
     evidence. A dependency kept only for suite/view ordering is documented
     as ordering, not as a used resource. -->

## Blocking points

<!-- Findings that block or weigh on the semantic migration to the
     target Odoo version. Include only:
     - a module, model or feature the code uses that is removed, merged
       or replaced (stock.inventory → stock.quant, uom.category removal,
       procurement.group → stock.reference, ir.model.access →
       ir.access);
     - an override or call broken by a signature/type/return change
       (product.template.description Text → Html, _render_qweb_pdf,
       _fields_view_get → get_view, purchase.report._select → SQL);
     - a semantic change not captured by a one-to-one rename
       (qty_done → quantity + picked, done → locked, raw-SQL schema);
     - a data migration;
     - a target dependency that is not installable;
     - a security issue to fix before porting.
     Do NOT list one-to-one field/method renames (product.supplierinfo.name
     → partner_id, product_uom → uom_id when semantics do not change),
     framework/base-class data-model or API changes (ir.model.access /
     ir.rule → ir.access and ir.access.csv, ir.cron numbercall/doall,
     res.groups.category_id → privilege_id when the standard mapping
     applies, Warning → UserError/ValidationError, self._cr/_uid/_context
     → self.env.*, SUPERUSER_ID import, fields.datetime, @api.model
     create, name_get, user_has_groups), view xpath/anchor/sequence
     changes, settings-view markup rewrites, menu/action xmlid changes,
     asset declarations or test/demo fixture mechanics: put them in
     Mechanical migration notes. Keep only the semantic part as a
     blocker when the mechanical change loses behavior (e.g. an ACL
     override that removed unlink/write cannot be expressed in ir.access
     without an unlink override or record rule; Warning used for a
     non-blocking dialog where UserError changes the UX; a cron code
     update that needs a migration script). Never write
     "Checked, not an issue", model evidence or any other non-finding
     here. Start each bullet with exactly `**Blocker**` (no
     High/Medium/Low or Major labels). If the target version adds a
     non-core dependency absent from the inventory, list it here; the
     orchestrator adds the `New - required by ...` row. One bullet per
     finding: `file:line` evidence, the version delta responsible
     (odoo-knowledge `versions/<X>.md`,
     `migrations/common-patterns.md`) and the recommended fix. Close
     with one line on the semantic effort and the deltas that drove it,
     consistent with `migration_effort_days` in the inventory CSV; the
     drivers are semantic breaks only, minor adaptations are mechanical. -->

## Mechanical migration notes

<!-- Toolable changes and minor one-to-one adaptations: attrs=, <tree>,
     t-esc, groups_id, ir.access.csv, self._cr/_uid/_context, UoM/float
     helpers, _sql_constraints, name_get, user_has_groups, hook
     signatures, res.config getters, plus one-to-one field/method
     renames, framework/base-class data-model changes (ir.model.access /
     ir.rule → ir.access and ir.access.csv, ir.cron numbercall/doall,
     res.groups.category_id → privilege_id when the standard mapping
     applies), base API renames (Warning → UserError/ValidationError,
     SUPERUSER_ID import, fields.datetime, @api.model create), view
     xpath/anchor/sequence changes, settings-view markup rewrites,
     menu/action xmlid changes, asset declarations and test/demo fixture
     mechanics. Give counts and file references, no effort. Write "None"
     explicitly. -->

## Stub variant

For a module skipped because it already tracks upstream (`1` in the
target version column, no exception comment), write only the header
block and replace the Description/Good/Bad/Blocking/Mechanical sections
with:

> Not audited: already available upstream on `<target>` with no local
> modification — tracks upstream, no migration work.

