# MCA MCP tools

The `odoo-mca` server exposes the tools listed below; the catalog may
show only a subset, so search for the `odoo-mca` tools if a call fails.

## Tool contracts and gotchas

- **`module_search` takes `name`, not `query`.** Unknown inputs are
  rejected with an error listing the allowed inputs, so a typo no longer
  returns an unfiltered first page. Filter with `name`, `version`, `org`,
  `repository`, `category`, or `author`.
- **`module_list_versions` is a hint, not an index.** It can return an
  empty list for a module that exists, stop before the newest version, or
  return duplicate scans for the same version with different manifest
  values. `module_search` and `module_get_details` are the primary
  authority for existence and for `last_scanned_commit`.
- **`module_get_details` can return no `modules` entry (empty or null)
  for an existing module.** It returned none for `repair` 20.0 while
  `module_search` and `code_search_elements` still found the module. It
  returns one entry per repository hosting the module; select the entry
  for the requested repository. If no entry is returned, cross-check
  `module_search` and the code scan before concluding that the module
  disappeared; treat the mismatch as an MCA scan/identity gap.
- **`code_search_elements` matches names with `ilike` by default.** Use
  `exact=True` to match a model, field or method name exactly; for data
  use the `xml_id` filter (full XML ID recommended) instead of the display
  `name`. `stock.quant` also returns `stock.quantity.history` when the
  filter is not exact.
- **`code_create_timeline` returns `{timeline: {id, state, ...}}`** on success
  and `{error: ...}` otherwise. The id/state are not at the top level.
- **Data `next_name` can be ambiguous across later versions.**
  `code_create_timeline` then fails with “Several data records match …
  Specify `next_module`”; pass `next_module` explicitly even when the full
  XML ID also contains the target module.
- **Run the same-module gate before `confirm=True`.** The detection recipe
  and classification table are in `audit-report.md`. Confirmed
  timelines cannot be retargeted or deleted through the MCP tools.
- **`code_list_timelines` returns the note and, in current builds, a
  `next` target reference.** Use it to deduplicate and to compare the
  intended target, but still call `code_get_next_version_element` to
  verify that a confirmed timeline actually resolves.
  `code_get_element_lineage` follows the full chain; use
  `code_get_element_history` for the timeline-linked steps.
- **The note is sanitized.** Use
  `<p>...</p><p>Source:</p><ul><li><a href="...">...</a></li></ul>`, as
  documented by the tool schema. Read the note back after creating it to
  confirm the URLs survived; `code_update_timeline` preserves the `<ul>`
  form. Wrap technical terms in `<code>...</code>` (module, model, field,
  method, XML ID, file path): that is the highlighting the existing
  timelines use and the sanitizer keeps; `<span>`, `class` and `style`
  are not an option. Do not use Markdown in notes, and keep version
  numbers, dates and prose plain (outside `<code>`).
- **`migration_get_module_status` returns an empty `migrations` list for
  standard modules.** The call still returns an object; check
  `migrations`, not the truthiness of the result. That is normal; it is
  not evidence that no migration happened.
- **`migration_get_module_status` reads migration scan data, with a
  timeline fallback.** When the module has no scan data, the tool returns
  one entry per confirmed module timeline instead: the timeline starting
  version as `target_version`, status `replaced` or `migrate`,
  `renamed_to`/`replaced_by` from the timeline, and no scan commits or PR
  URL. These entries are timeline-derived, not scan results: do not treat
  them as evidence that a migration scan ran. Draft timelines never
  appear, and modules with neither scan data nor confirmed timelines
  still return an empty list.

## Repositories and modules

| Tool | Purpose |
|---|---|
| `repo_list_versions` | Odoo versions known to the MCA. |
| `repo_list_repositories` | Organizations, repositories, branches. |
| `module_search` | Search modules by name, version, repo, category, author. |
| `module_list_versions` | All versions of a module across versions/repos. |
| `module_get_details` | Manifest, dependencies, SLOC, URLs, scan commit. |
| `module_get_dependencies` | Direct/recursive dependencies or reverse deps. |

`module_search` arguments and return shape: see the tool schema at call
time. It returns `total` and `modules[]` with `module`, `version`, `org`,
`repository`, `removed`, `installable`, and the manifest summary.

## Migration

| Tool | Purpose |
|---|---|
| `migration_get_module_status` | Status per migration path (scan data, confirmed-timeline fallback). |
| `migration_get_data` | Scan data for a source/target pair. |
| `migration_list_timelines` | Module timelines, draft or confirmed. |
| `migration_create_timeline` | Create a module timeline (draft, or confirmed for high confidence). |
| `migration_update_timeline` | Update a draft module timeline, or annotate a confirmed one (note only). |
| `migration_delete_timeline` | Delete a draft module timeline. |

`migration_list_timelines` returns an empty `timelines` list for standard
Odoo modules: it is populated by OCA migration projects, not by the module
index. An empty list does not mean the module never changed. It returns
`total`; all matching timelines are returned when `limit` is omitted, and
`limit`/`offset` can paginate larger sets.

An **OCA timeline** is a module timeline whose source repository is an
OCA repository. An OCA module absorbed into core is recorded as
`replaced` with the core module as `new_module`, even when the module
name disappears (`mail_preview_base` 15.0 -> `mail`, from the 16.0
`apriori.py` `merged_modules` entry). The module status may report
`moved_to_standard` for this case, or `replaced` with `replaced_by` once
the timeline exists; before the timeline it can still say `migrate`, so
use `apriori.py` as the authority.

`migration_create_timeline` arguments: see the tool schema at call time.
Key semantics: `confirm=True` requires a `Source:` URL in the note;
`repository` disambiguates when several repos host the module.

A module timeline supports renames and replacements only: a module with no
successor has no module timeline. The successor is the module named by
`apriori.py` or the rename/merge evidence, even when it is a core module
with a different name.

`starting_version` is derived by the server (the next available Odoo
version after the source module branch). The target module may be first
scanned later than `starting_version`; record that MCA scan gap in the
note instead of treating it as an invalid mapping.

## Code elements

| Tool | Purpose |
|---|---|
| `code_search_elements` | Search models, fields, methods, data. |
| `code_get_element_details` | Full code, JSON, XML for one element. |
| `code_get_next_version_element` | Next version, via confirmed timelines. |
| `code_get_element_history` | Timeline-linked version chain of an element. |
| `code_get_element_lineage` | Full lineage to `to_version` (default: latest), jumping gaps. |
| `code_get_elements_lineage` | Batch lineage for 1-100 elements. |
| `code_list_absent_elements` | Elements absent from the next version (source to-do list). |
| `code_list_timelines` | Code timelines, draft or confirmed. |
| `code_create_timeline` | Create a code timeline (confirmed for high confidence, draft otherwise). |
| `code_update_timeline` | Update a draft code timeline, or annotate a confirmed one (note only). |
| `code_delete_timeline` | Delete a draft code timeline. |

`code_get_elements_lineage` additionally takes `elements` (1-100 element
identities) and a shared `to_version`. It returns `results[]`; each result
carries the input `element`, its `lineage` (same shape as above) and a
per-element `error`.

`code_create_timeline` arguments: see the tool schema at call time.
Key semantics: `next_name` is required for a rename, forbidden for a
removal, and omitted for a pure move when `next_module`/`next_model`/
`next_repository` is set; `confirm=True` requires a `Source:` URL in
the note. A target hosted by another repository requires
`next_repository` ('name' or 'org/name'), usable alone for a pure move
when the target module (and model) is hosted by that repository; like
the other `next_*` inputs, it is forbidden for a removal.

For data, a full `next_name` infers the target module only when the XML ID
is unambiguous across later versions; pass `next_module` otherwise. A
target module named by OpenUpgrade must still be checked against the MCA
scan (the record may have stayed in the source module, or a module rename
may have changed the local XML ID).

`code_create_timeline` returns `{timeline: {id, state, ...}}` on success
and `{error: ...}` otherwise. The id and state are not at the top level.
A draft can later be confirmed with
`code_update_timeline(confirm=True)` once its note carries a source URL.

`code_list_absent_elements` arguments: see the tool schema at call time.
Page with `limit`/`offset` (default page size 50) until `total` is
reached.

Data elements are always restricted to records loaded by the module
(`loaded=True`); unloaded records never appear in the list. Setting any
data filter restricts the search to data elements.

It returns `total`, `next_version`, `counts`, and `elements`.

- `total` is the number of elements matching all filters, including the
  timeline filters, before pagination.
- `counts` gives the current distribution over `uncovered`, `draft`,
  `removed` and defensive `moved`. It is computed from the timeline objects
  before the timeline filters, so it still shows the full distribution when
  a timeline filter is used. Confirmed `moved` elements leave the absent
  list, so `counts.moved` normally stays at 0; do not use it as a progress
  metric. Measure progress with the drop in `total`.
- Each element carries `element_type`, `module`, `version`, `model`, `name`
  (full XML ID for data), `org`, `repository`, and `timeline`:
  - `timeline=null`: no timeline, to analyze;
  - `timeline.state="draft"`: a draft timeline exists, pending
    review;
  - `timeline.type="removed"` with `timeline.state="confirmed"`: a
    confirmed removal, intentionally still listed.
  - `timeline` also carries `id` and `target` (the target element for a
    move, confirmed or proposed).
- Data elements also carry `data_type` (`data` / `demo`), `noupdate`,
  `is_override`, and `overridden_xml_id`.
- Model elements carry `next_defined_in`, the modules defining the same
  model in the next version.

`code_list_timelines` arguments: see the tool schema at call time.
It returns `total` and `timelines`; page with `limit`/`offset` until
`offset + len(timelines) >= total`. The list exposes the source identity,
`element_type`, `timeline_type`, `state`, `note`, and (in current builds)
a `next` target reference. Still verify the target with
`code_get_next_version_element` rather than relying on the list alone:
only a confirmed timeline actually resolves, and a draft reports its
target without changing the element state. For a chain, use
`code_get_element_history` or `code_get_element_lineage`.

For data timelines, `model` is the record model (e.g. `ir.ui.view`) and
`name` is the **full XML ID** (e.g. `project.assets_backend`). Do not pass
the concatenated display form as the element identity.

In `code_search_elements`, a data element has two identifiers:
`name` is the **display name** (it may equal the local XML ID for
views/actions, but for records such as access rules it is a human label
like `Administrators can access all User Settings.`) and `xml_id` is the
**full** XML ID (`product.report_simple_label2x7`). Use the `xml_id`
filter to search by it directly, and build lookup indexes from `xml_id`,
never from `name`, when comparing against a timeline.

## Element identity

| Type | Identity |
|---|---|
| `model` | model name (`stock.move`) |
| `field` | `model` + field name (`stock.move.product_uom`) |
| `method` | `model` + method name (`stock.move._action_assign`) |
| `data` | full XML ID (`stock.access_stock_lot_user`) |

## Semantics to remember

- `code_search_elements` is capped at 500 rows per call. Page with
  `limit=500` and `offset` until `offset + len(elements) >= total`, then
  work in memory. For data elements, the `name` filter matches the display
  name, the local XML ID and the full XML ID. Use `exact=True` for
  models/fields/methods and the `xml_id` filter for data; otherwise the
  name filter is `ilike`. The returned `name` is the display name;
  compare data identities with `xml_id`.
- **The MCA note is sanitized** — canonical format and `<code>`
  convention: the gotchas section above. A readability pass on a draft
  is a note-only `migration_update_timeline` / `code_update_timeline`
  call.
- `code_get_element_details` returns the details under `element`:
  `fields[]`/`methods[]`/`inherit` for a model, `code` for
  fields/methods, and `data_json`/`data_xml` for data. For data, it also
  reports `data_type`, `noupdate`, `loaded`, `is_override`, and
  `overridden_xml_id`. A model's `fields[]`/`methods[]` cover that
  module's model element, so call it per `(module, model)` rather than
  assuming it aggregates every extension.
- `code_list_absent_elements` is the primary source-side inventory. It
  resolves through confirmed module/code timelines: a draft module
  timeline does not move the source elements to the successor module. It
  returns only elements absent from the next version; elements whose next
  version is not scanned are excluded (use
  `code_get_next_version_element`'s `state="unknown"` to detect that
  case). Its `next_version` is the next global Odoo version, not
  necessarily the module's next available version.
- Start from `timeline_state="none"`. A confirmed `moved` timeline
  removes the element from the list; a confirmed `removed` stays listed
  with `timeline.type="removed"`; a draft stays listed with
  `timeline.state="draft"`. Use `timeline_state="draft"` to
  review proposals and `timeline_type="removed"` to report confirmed
  removals.
- Data elements are always restricted to loaded records. Classify them
  with the filters and output fields:
  - `is_override=True`: an override of another module's record, report
    an extension removal;
  - demo (`data_type="demo"`) or noupdate (`noupdate=True`): may be
    matched when explicit deletion, rename or move evidence exists;
  - structural records (`data_type="data"`, `noupdate=False`,
    `is_override=False`): normal matching;
  - population/reference records (country, state, language, currency,
    chart templates, tax/report lines): report the dataset;
  - UoM records/categories are structural: keep per-record timelines when
    the evidence exists.
- For model elements, a non-empty `next_defined_in` means the model still
  exists in another module (typically `base`). If the source element is
  an extension (`inherit` non-empty), report an extension removal, not a
  model removal. If the source owns the model (`inherit: []`), treat it
  as a cross-module model move and verify the target module.
- `code_get_element_details` on a model returns `inherit` and `inherits`.
  A non-empty `inherit` means this module element is an extension; see the
  pre-confirm gate in `audit-report.md` before targeting another module.
  `inherits` lists the delegated models.
- `code_get_next_version_element` and `code_search_elements` resolve the
  actual target; use them on the target version rather than assuming
  `next_version`.
- `code_get_next_version_element` follows confirmed timelines only:
  `state="available"` means resolved, `state="absent"` with `next=null`
  means no confirmed link, and `state="unknown"` means the next
  version/branch is not scanned. Its `timeline` reports the linked
  timeline; a draft timeline has `timeline.state="draft"` and
  `timeline.target`, but `next` remains null. Use it to deduplicate or
  review, never as a confirmed link.
- `code_get_element_lineage` walks the full chain to a target version
  (`to_version`, default latest known). It follows same-name
  continuations, confirmed timelines and module/model lineage, and jumps
  versions missing from the MCA. Version jumps are gaps, not removals. It
  returns `start`, `target_version` and `steps[]`, each step with an
  element and its outgoing timeline. Use it to report an element's
  evolution; use `code_get_elements_lineage` to batch 1-100 elements.
- Drafts are not applied to the analysis. Only confirmed timelines are
  followed by `code_get_next_version_element`, the migration analysis,
  and the absent list's timeline state.
- `code_list_timelines` is paginated (default 50 rows). Page to `total`
  before deduplicating; use `state`, `timeline_type` and `element_type`
  to narrow the listing. `migration_list_timelines` returns `total`; all
  matching module timelines are returned when `limit` is omitted, and
  `limit`/`offset` can paginate larger sets.
- `confirm=True` requires a Source URL and is one-way. Confirm only
  high-confidence evidence; keep LESS-CONFIDENT matches as drafts.
  Confirmed timelines can only be note-annotated.
- Before creating, verify the target and the source in the MCA (see SKILL
  Step 7). `code_create_timeline` does not enforce source absence.
- `code_create_timeline` accepts `next_module`/`next_model`; use `moved`
  when the target exists, `removed` only when it does not.
- `repository` is required when several repositories host the source
  module. A target hosted by another repository (e.g. an OCA element
  moved into an `odoo/odoo` module) requires `next_repository` ('name'
  or 'org/name'); without it, cross-repository targets are rejected
  unless they are reached through a confirmed module
  rename/replacement timeline. With `next_repository` and no
  `next_module`, the source module's lineage is resolved in that
  repository; if the module is not hosted there, data elements with a
  full XML ID `next_name` fall back to a repository-wide search and
  other elements fail with an error asking for `next_module`.

## Update or annotate timelines

Both update tools accept the source identity plus the fields to change;
on a draft, omitted `next_*` inputs reuse the current target if any
(name, module, model and repository), else the source identity. Pass
only `note` to annotate a draft, or
a confirmed timeline (note-only; HTML + Source URL required) without
touching the rename. On a confirmed timeline, pass **only** `note`, the
source identity and `repository`: including `timeline_type`, `next_name`,
`next_module`, `next_model` or `next_repository` — even with the
existing value — is rejected with “only its note can be updated”. A
draft timeline can be confirmed with `confirm=True` once the note
carries a Source URL. Once confirmed, semantic fields cannot be
modified. For code elements, confirm HIGHLY-CONFIDENT matches and keep
LESS-CONFIDENT matches as drafts for human review.

```text
code_update_timeline(element_type=..., version=..., module=...,
                     model=..., name=..., repository=...,
                     next_module=..., next_model=...,
                     next_repository=...,
                     note=(
                       '<p><existing note></p><p>Source:</p><ul>'
                       '<li><a href="<ODOO_COMMIT_URL>"><ODOO_COMMIT_URL></a></li>'
                       '<li><a href="<OPENUPGRADE_URL>"><OPENUPGRADE_URL></a></li>'
                       '</ul>'
                     ))

migration_update_timeline(module=..., version=..., repository=...,
                          note=(
                            '<p><existing note></p><p>Source:</p><ul>'
                            '<li><a href="<ODOO_COMMIT_URL>"><ODOO_COMMIT_URL></a></li>'
                            '<li><a href="<OPENUPGRADE_URL>"><OPENUPGRADE_URL></a></li>'
                            '</ul>'
                          ))
```

Deduplicate the `Source:` suffix: check the current note first.
