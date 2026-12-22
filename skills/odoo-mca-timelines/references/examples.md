# Worked examples

Concrete cases from real curation runs. Use them to calibrate decisions,
not as a substitute for the element-specific evidence.

## Module lineage is not model lineage

Confirming the module timeline alone is not enough when model names change.
An absorbed module with an explicit `apriori.py` rename/merge entry gets
its module timeline without asking, within the requested version range;
the table lists model timelines that still need their own links.

| Module | Target | Model timelines still needed |
|---|---|---|
| `coupon` 15.0 | `loyalty` (renamed) | `coupon.coupon` -> `loyalty.card`, `coupon.program` -> `loyalty.program`, `coupon.reward` -> `loyalty.reward`, `coupon.rule` -> `loyalty.rule` |
| `gift_card` 15.0 | `loyalty` (replaced) | `gift.card` -> `loyalty.card` |
| `hr_contract` 18.0 | `hr` (replaced) | `hr.contract` -> `hr.version`, plus field renames |
| `l10n_fr_fec` 17.0 | `l10n_fr_account` (replaced) | `account.fr.fec` is removed; no successor model |
| `sale_product_configurator` 17.0 | `sale` (replaced) | `sale.product.configurator` is removed |

## OCA module absorbed into core

`mail_preview_base` 15.0 (OCA/social) -> `mail` 16.0 is a `replaced`
module timeline, not a rename: OCA/social's 16.0 branch has no
`mail_preview_base` directory, PR #1183 was closed because the preview is
included in core, and OpenUpgrade 16.0 lists
`"mail_preview_base": "mail"` in `merged_modules` under `# OCA/social`.

The module's JS extended the legacy `mail.DocumentViewer`, which 16.0
removes (commit `44cfa0358737`); the replacement is the core
`AttachmentViewer`/`AttachmentViewerViewable` preview (commit
`f3590959b0d3`). Cite the apriori entry, the OCA PR and the core
commit/source in the note.

The module has no models, fields or methods. Its one `ir.ui.view`
(`view_attachment_form_mail_preview_base`) has no successor in core and
stays uncovered: report it, do not invent a `moved` target.

## Target-branch PR and scan gap

`stock_picking_type_shipping_policy` 17.0 (OCA/wms) ->
`stock_picking_type_force_move_type` 18.0 (OCA/stock-logistics-workflow)
is confirmed from
[PR #1888](https://github.com/OCA/stock-logistics-workflow/pull/1888),
whose title says "(was stock_picking_type_shipping_policy)" and whose
body says the module moved
repositories and the old `shipping_policy` field is replaced by
`force_move_type`. The source module last exists in 17.0 and the target
is first scanned in 18.0. The timeline is created at source 17.0, starts
at 18.0, and the note states the target version and the repository move.
Cite the target-branch PR first, then the migration commit and both
module trees.

When the source module disappears several versions before the target is
first scanned, the same rule applies, but confirm only if the rename is
explicit (target-branch PR/commit, apriori entry or migration script) and
state the MCA scan gap in the note. Otherwise keep the timeline as a
draft.

## Add-only merge commit on a branch-creation repo

`sale_procurement_group_by_line` 18.0 (OCA/sale-workflow) ->
`sale_stock_reference_by_line` 19.0 was confirmed from four merged
sources: PR #3947 ("[19.0][MIG] sale_procurement_group_by_line: Migrate
to 19.0 (renamed to sale_stock_reference_by_line)"), the OpenUpgrade
`apriori.py` `renamed_modules` entry (PR #6096), the migration-scripts
PR #4769 whose `pre-migration.py` renames the field
`procurement_group_id` -> `stock_reference_id` via
`openupgrade.rename_fields`, and the raw 18.0/19.0 `model/sale.py`
comparison (identical `_get_procurement_group_key` ->
`_get_stock_reference_key` body). The 19.0 branch was created fresh, so
PR #3947's merge commit `92f7b2d` lists only `added` files (37 adds, 0
removals): the old module never existed on that branch, and the
add-only commit plus the explicit PR title is valid per-element
evidence. The confirmed module timeline auto-resolved the same-name
model extensions and `_action_launch_stock_rule`, leaving only the
three renamed elements for code timelines. Both evidence PRs were still
open when the run was planned and were merged before execution:
re-check merge state at creation time. All verification was done
through the GitHub REST API and `raw.githubusercontent.com` — no local
sale-workflow clone existed.

## Module split example

`delivery` 16.0 -> 17.0 is a split, not a rename: `delivery` survives while
stock-related fields, views, and the package wizard move to
`stock_delivery`. Create no module timeline; use per-element `moved` with
`next_module="stock_delivery"`. Extension models such as `stock.picking`
and `stock.move` remain defined in other modules: report them, do not
turn them into removals.

## Data target reconciliation

OpenUpgrade rename lists describe the migration intent; the MCA scan is
the authority for the target identity.

- `payment.payment_acquirer_kanban` / `_list` / `_search`: the script
  names `account_payment`, but the records stayed in `payment`.
- `payment.payment_acquirer_test`: the script names
  `payment_provider_test`, but `payment_test` was renamed `payment_demo`,
  so the actual target is `payment.payment_provider_demo`.
- A full target XML ID that exists in several later versions requires an
  explicit `next_module` in `code_create_timeline`.

## Related commit is not rename evidence

`stock.move.line.qty_done` 16.0 -> `stock.move.line.quantity` 17.0 shows
why `git log -S` hits must be checked against the diff:

- `f9867a5fa572` — "[IMP] mrp, *stock*: change move quantity reporting"
  changes `stock.move` quantity-reporting semantics. It touches
  `addons/stock/models/stock_move.py` but not `stock_move_line.py`, so it
  cannot explain the move-line field.
- `7dda6bb92715` — "[REF] stock: quantity pocalypse" removes
  `stock.move.line.qty_done`, adds `quantity` and `picked` in
  `addons/stock/models/stock_move_line.py`, and renames
  `stock.move.quantity_done` in `stock_move.py`. It is the correct commit
  for both fields.

Verify each element separately even when two renames come from the same
refactor. The same commit introduces the companion `picked` boolean, so
the note should mention it; the target remains `quantity`.

## Same-module mislinks to avoid

These were confirmed before the pre-confirm gate was applied; they now
require a UI retarget:

| Source | Confirmed target | Preferred target |
|---|---|---|
| `repair@16.0 repair.line` | `stock/stock.move` | `repair/stock.move` |
| `point_of_sale@17.0 pos.combo` | `product/product.combo` | `point_of_sale/product.combo` |
| `point_of_sale@17.0 pos.combo.line` | `product/product.combo.item` | `point_of_sale/product.combo.item` |
| `point_of_sale@18.0 procurement.group` | `stock/stock.reference` | `point_of_sale/stock.reference` |
| `point_of_sale@18.0 product.packaging` | `product/product.uom` | `point_of_sale/product.uom` |

The source modules all carry the target model as an extension. Run the
gate in `audit-report.md` before `confirm=True`.

## Invalid data moves

The old XML ID still resolved in the target version, so the move was
skipped:

- `l10n_fr.dom-tom`: the analysis listed it as renamed to `base`, but the
  old ID still existed at 19.0.
- `point_of_sale.product_product_consumable`: still present at 18.0.

## MCA data scan gaps

These explicit rename targets were not present in the MCA data scan, so
no timeline was created:

- `website_event.constraint_event_registration_answer_value_check` ->
  `event.*`
- `point_of_sale.constraint_pos_order_line_uuid_unique`,
  `constraint_pos_order_uuid_unique`,
  `constraint_pos_payment_uuid_unique`

## Method extraction to a mixin

Cross-model method moves are drafts unless a commit confirms them:

- `hr_attendance@16.0 hr.employee._compute_presence_icon` ->
  `hr_attendance/hr.employee.base._compute_presence_icon`
- `analytic@17.0 account.analytic.line._compute_auto_account`,
  `_inverse_auto_account`, `_search_auto_account` ->
  `analytic/analytic.plan.fields.mixin`
- `point_of_sale@19.0 pos.session._load_pos_data_relations` ->
  `point_of_sale/pos.load.mixin._load_data_relations`

The scanner can misattribute a candidate module because of class
inheritance. Re-search the exact model/name in the MCA; for example
`_sms_get_number_fields` was reported as `sms/base` while the MCA target
is `sms/mail.thread.phone`.

## Population data sets

Report these as one dataset, no per-record timelines:

- `l10n_fr` 17.0 -> 18.0: 2,813 chart-template/report records moving to
  `l10n_fr_account`.
- country/state/language/currency rows moved from `l10n_*` to `base`.
- chart templates, tax/report population lines.
- large mechanical sets without element-specific evidence (e.g. 360 demo
  `account.analytic.line` records in `hr_timesheet`, 150 in
  `sale_timesheet`).

## Structural data timelines

Per-record timelines are appropriate when there is element-specific
evidence:

- ACLs/rules, including `ir.model.access`/`ir.rule` -> `ir.access`
  conversions, because custom modules override them;
- menus, actions, views/report templates, groups, payment
  methods/providers;
- UoM records and categories (`uom.uom`, `uom.category`): custom modules
  extend them, and the 19.0 UoM refactor renames/removes many of them;
- demo records (real XML IDs, occasionally referenced by custom demo
  modules);
- `noupdate` records with explicit rename/move evidence.

## Apriori key quirk

The 16.0 `merged_modules` contains `"gift_card "` with a trailing space.
Strip keys before lookup, or the `gift_card` -> `loyalty` merge is missed.

## Dry-run decisions (19.0 -> 20.0)

`phone_validation`:

- `phone_validation.access_phone_blacklist_all` is part of the 20.0
  `ir.model.access` -> `ir.access` conversion: create the per-record
  timeline when the mapping is explicit (custom modules may override it).
- `_phone_sanitized_search_index_exists` and
  `_onchange_phone_validation` are removed with no successor: report, no
  method timeline. The scanner labelled the latter `model_removed` even
  though `phone_validation/res.partner` still exists as an extension;
  verify the model in the MCA before trusting that status.

`calendar`:

- `res.users.settings.calendar_default_privacy` ->
  `calendar.calendar.calendar_default_privacy` is an explicit cross-model
  move (commit `c03c3502040d`: “field was moved from user_settings to the
  individual calendars”). Confirmed.
- `res.users.calendar_default_privacy` is the computed proxy over the
  settings field: same target, draft (secondary source).
- `calendar.filters.partner_checked` is removed (commit
  `8b031fa8ba06`); `active` already existed and is not a rename.
- `calendar.event.activity_ids` is still provided by
  `mail.activity.mixin` in 20.0; the calendar element is an extension
  removal, not a field removal.
- `calendar.popover.delete.wizard.delete` -> `requested_action` is not a
  rename (different selection values); report.
- The provider-config fields/methods/ACLs/views are covered by the
  confirmed model removal; create per-record ACL/view timelines only when
  the evidence is element-specific, otherwise report the set.
- The delete-wizard ACL/view/action changes are explicit in commit
  `2a9413ea4def`; per-record timelines may be created for them.
