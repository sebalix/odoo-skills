# Module Inventory Report

Build the module inventory CSV — one row per module in the audited project,
grouped by origin and upstream repository. The file is a flat CSV that
imports directly into Google Sheets; grouping is expressed by the sort
order and the `origin` / `upstream` columns (pivotable in the spreadsheet).

## Input: ask the user first

Before computing anything, ask the user for an existing module list (CSV or
any tabular export: previous audit, Odoo instance export, asset register)
containing any of: module list, availability per version, LOC stats.

- Provided → digest it: keep its LOC numbers as-is and convert its
  availability statuses to `1`/`0` (`1` = available and installable,
  `0` = not); move only the non-obvious details to `comment` (see
  Comment policy).
- Missing or partial → compute the missing values following the rules below.

Whatever the source, the output CSV doubles as the input file for the next
audit: when availability had to be resolved online, the result is in the
file, and the next audit digests it instead of re-querying.

## Module discovery

Locate the modules in the current directory tree — the audit audits the
code found on disk:

```bash
find . -name '__manifest__.py' \
  -not -path '*/.git/*' -not -path '*/node_modules/*'
```

Each hit's parent directory is a module. Reconcile the hits with the
user's list before computing anything:

- The inventory covers the installed module set (the user's list or an
  instance export). A module found on disk but not installed is added
  only when it is a candidate for the migration; mark it `not installed`
  in `comment` and do not write a module report for it. Otherwise leave
  it out and mention it in the global report's scope.
- In the list but not found on disk (typically an OCA/third-party
  dependency) → keep the row; it gets no module report. Its LOC comes
  from the upstream scan when the `odoo-mca` MCP server is available
  (see `mca.md`). Do not add `not found on disk` to `comment` for an
  external dependency — the `origin` column already says the module is
  not project code; note it only when a project-owned module is missing.
- Several copies of the same technical name → ask the user which copy is
  authoritative before auditing. If the deployed copy cannot be proven
  (empty `addons_enabled`/symlink placeholders), use the ordered evidence
  — deployment script/symlinks, manifest version, upstream merge state,
  file hashes — and record `unverified` in the audit notes (or the
  source-mapping appendix when one is produced); do not guess.

## Output format

One file, `odoo-audit/module-inventory.csv`, rows sorted by origin (in
the order `odoo-core`, `odoo-enterprise`, `oca`, `third-party`,
`custom`), then upstream, then `dep_lvl` ascending, then technical name.
See
`inventory-template.csv` for the exact header and example rows.

The file must round-trip through LibreOffice: UTF-8, comma-delimited,
quoted multi-line cells, one fact per line. Preserve the row terminator
of an existing file; LibreOffice may save LF, so do not force CRLF. New
files may use LF.

| Column | Content |
|--------|---------|
| `origin` | `odoo-core`, `odoo-enterprise`, `oca`, `third-party`, `custom` |
| `upstream` | normalized git remote: `odoo/odoo`, `odoo/enterprise`, `OCA/server-tools`, `vendor/foo`; `-` for custom modules |
| `technical_name` | manifest directory name |
| `dep_lvl` | 1-based non-standard dependency depth including the module itself: `0` = standard/enterprise; `1` = non-standard leaf; `N` = 1 + max(level of direct non-standard dependencies). Map it from the `global_dependency_level` / `non_std_dependency_level` fields of `module_get_details` / `module_search` when available; compute from local manifests otherwise. |
| `dependencies` | direct non-standard dependencies, one per line (sorted); standard/enterprise dependencies are omitted. |
| `loc_python`, `loc_xml`, `loc_js`, `loc_css` | lines of code per language (counting rules below) |
| `<X.0>` ×3 | one column per version for the last 3 stable Odoo versions at audit time (e.g. `18.0`, `19.0`, `20.0`): `1` when the module is available and installable in that version, `0` otherwise (encoding in Availability resolution) |
| `pr` | `<target version>: <url>` of the last open/unmerged migration PR whose target version is still above the highest available version; empty when none or when the target version is already available (see Migration PR) |
| `comment` | empty by default; exception-only notes — see Comment policy |
| `migration_effort_days` | semantic migration effort to the confirmed target version; the global mechanical sweep is not included (rubric below) |

Use `dep_lvl` to order the ports: non-standard modules at level `1` have
no non-standard dependency and can move first; a module at level `N` waits for
its level `N-1` dependencies. `0` means standard/enterprise. Use the **max** depth (longest non-standard
chain), not the shortest. Leave it empty and mark `unknown` when a non-standard
dependency is missing or the graph has a cycle.

`dep_lvl` and `dependencies` describe the **actual manifest**, not a
recommended cleanup. If the audit recommends adding or removing a dependency,
record it in the module report; update the CSV only after the manifest changes,
then recompute `dep_lvl` and re-check the reverse dependency and
`New - required by ...` rows. Standard dependencies (for example `mail`) are
omitted from the CSV but still belong in the report's dependency check.

### Comment policy

`comment` is empty by default: the `origin`/`upstream` columns and the
version columns already carry most of the information. Use it only for
facts that the `1`/`0` columns cannot express. A comment may span several
lines inside the quoted CSV cell; put one fact per line, and put each
alternative on its own line, without blank lines. Never write a negative
non-finding (`no OCA equivalent`, `no upstream`, `no alternative`, `keep
custom`, `installed`, `to migrate`): if there is no exception, leave the
cell empty. Never use semicolons to separate facts or write a prose
paragraph.

- `not installed` — a module found on disk but absent from the installed
  set (no module report is written for it).
- `local modifications — PR <url>` — an upstream version exists (column
  `1`) but cannot be tracked as-is; this URL is the merge/review PR,
  distinct from the migration PR in `pr`.
- For a fork or local patch, state the **local delta / technical debt**
  only — what is missing upstream — not the upstream PR history or a
  sequence of PR iterations. If the fork is obsolete because the change
  was merged upstream or core now provides the feature, replace the
  comment with a one-line `replaced by <module>` / `removed` and drop the
  fork.
- `renamed to <module>` — the successor drives the 1/0 columns; name it.
- `removed` / `replaced by <module>` — a `0` with a known alternative;
  keep it short.
- `replaced by core <feature> in <target> — drop` — a project module
  whose feature is now native in core and which owns no state to migrate;
  use this with `migration_effort_days = 0`, not as a port estimate.
  Omit conclusions that add no column-level information (for example
  “no drop-in alternative”); name the alternative and its target PR only.
- `New - required by module X` — a non-core dependency introduced by a
  target-version manifest. Use `New - required by modules X, Y` for
  several requirers, and append `unknown`, `renamed to Y` or
  `replaced by Y` on separate lines only when needed. This supersedes
  `not installed` for that row.
- `unknown` — the availability could not be determined (unscanned
  repository or branch); `0` is not evidence of absence.
- `Apps Store modules 20.0 — source not public` — commercial listing in the
  modules catalog on the target version; counts as available (0.25 day
  integration). Use `Apps Store themes 20.0 — source not public` for a theme,
  and `Apps Store modules 18/19 — 20 not listed` when the listing stops
  earlier.
- `no public source or Apps Store listing` — neither a public branch nor a
  listing was found; local port or replacement.
- `bundled <origin> module, backported/renamed` — provenance for a
  vendored module.
- `vendored code inflates LOC` or `LOC unavailable` — only when it
  explains the numbers.

Do not write `installed`, `custom`, `to migrate`, an availability
sentence, the mechanical-pattern exclusion, the effort rationale or a
duplicate of the migration PR URL in `comment`; a distinct
local-modification/review PR may be named there. Those facts live in the
columns, the module report's Blocking points and the global report.
`installable: False` on a target branch is a normal sign that the module
has not been migrated: encode it as `0` and leave `comment` empty. Keep
`comment` tool-agnostic: never name the MCA or its tools; cite the
upstream module, version and URL instead.

Example: `no OCA equivalent; keep custom` is noise and must be removed;
leave the cell empty, or write facts such as `replaced by core mrp in
20.0` / `migrate notes to note`.

### Editing an existing CSV

Preserve the file's formatting: the row terminator (CRLF or LF) and the
line breaks inside quoted multi-line cells. Never rewrite the whole file
with a generic writer that changes line endings. LibreOffice may normalize
the whole file to LF; do not convert it back to CRLF — keep the file's
current terminator so subsequent saves produce minimal diffs. After
editing, check `git diff --stat`: the diff must touch only the intended
rows. If the whole file changed, restore its current row terminators and
re-apply the intended cell edits.

### New dependencies introduced by target versions

A target-version manifest can add dependencies that are not installed in
the project. They can add migration work and must not be forgotten.

- For each audited module with a target manifest (external module or a
  renamed successor), compare the target `depends` with the installed set
  and the inventory.
- Add every new **non-core** dependency as a row: origin/upstream, LOC,
  1/0 availability, PR, `comment` = `New - required by module X`, and
  `migration_effort_days` = 0 for an external upstream port (estimate it
  only if the project owns the port). It gets no module report unless it
  is project-owned and on disk.
- Recurse into the newly added dependencies' target manifests; stop when
  no new non-core module remains. Do not re-list the existing installed
  dependency tree.
- Skip new standard Odoo dependencies unless the user explicitly asks to
  include them; they need no port.
- When the target manifest is only on a migration PR, use the PR's
  manifest (diff/API) as the target source.
- For an App Store-only module with no target manifest, read the target
  version's **Community Apps Dependencies** list on its listing and add those
  modules as `New - required by module X`; recurse. They are external
  upstream ports (0 effort) unless the project owns the port.
- If several modules require the same new dependency, merge them into
  `New - required by modules X, Y`.

### Migration PR (`pr`)

Record `<target version>: <url>` of the **last open (or
closed-unmerged) migration PR whose target version is still above the
highest available version** for the module. A PR for 19.0 is valid when
19.0 and 20.0 are not yet available. A merged PR means its target
version is already in the stable branch: do not put it in `pr`; start
from that stable version instead. This is the starting point for the
port: use the PR when present, otherwise the last stable branch version
available.

- Consider only target versions above the highest `1` in the version
  columns. Example: a module available on 18.0 but not 19.0/20.0 can
  carry a 19.0 or 20.0 PR; a module available on 20.0 carries none.
- Prefer an open PR; use a closed-unmerged PR only when no open one
  exists. Never use a merged PR.
- Search the module's current upstream repository and any repository it
  moved to: modules can move between OCA repositories between versions.
- A migration PR can be closed and reopened in a different repository
  when the module moves. Read the closed PR's comments for the
  replacement link and keep the open URL; do not keep the closed one.
- Use the MCA `pr_url` fields when available (`module_get_details`,
  `migration_get_module_status`); otherwise search the upstream
  repository's PRs for `[MIG] <module>`, `[PORT] <module>` or
  `[FW] <module>`.
- Write the cell as `<target version>: <url>`, for example
  `19.0: https://github.com/OCA/manufacture/pull/1830`. The version is
  the PR's target/base branch, not the project version.
- Leave the cell empty when no such PR exists; do not use `-`.
- For a `To review` module already available on the target, `pr` is
  empty unless a migration PR exists; the local merge/review PR belongs
  in `comment`.
- For a renamed module, search the successor's PRs as well; use the
  successor PR when the successor is not yet available.
- Do not repeat the migration PR URL in `comment`; a distinct
  local-modification/review PR may be named there.

## Origin & upstream detection

Determine `origin` and `upstream` in this order:

1. Git remote of the repository containing the module: `odoo/odoo` →
   `odoo-core`, `odoo/enterprise` → `odoo-enterprise`, `OCA/<repo>` → `oca`,
   any other remote → `third-party`. Modules in a repo without a remote, or
   in the project's own repo → `custom`.
2. Manifest metadata fallback: `Odoo Community Association (OCA)` in
   authors → `oca`; OPL license → `odoo-enterprise`; Odoo S.A. + LGPL →
   `odoo-core`.
3. Project conventions: ask the user which directories/repositories hold
   the custom modules.

When the origin is ambiguous, ask the user instead of guessing. A forked or
locally modified OCA/standard module keeps its origin; record the
modification in `comment` — it usually blocks upstream tracking and raises
migration effort.

Modules can move between OCA repositories between versions. Set `upstream`
to the **latest repository** hosting the module (the highest available
version), not necessarily the 14.0 source checkout; keep the 14.0 source
path/commit in the source appendix. Example: a module in OCA/wms at 14.0
and OCA/stock-logistics-workflow at 18.0 has upstream
OCA/stock-logistics-workflow.

When the `odoo-mca` MCP server is available, corroborate the remote
with `module_get_details` (`repository`, `is_standard`,
`is_enterprise`, `is_community`, `url`). Do not override an explicit
local remote: a fork stays `third-party`; record the canonical upstream
in `comment`.

## LOC counting

- Count LOC from the module directory on disk, always.
- When a row has no module directory on disk (typically a dependency),
  take the LOC from the upstream scan through the `odoo-mca` MCP server
  when available: `module_get_details` returns `sloc_python`,
  `sloc_xml`, `sloc_js` and `sloc_css` for the scanned version (see
  `mca.md`). Do not expand the inventory with the existing transitive
  dependencies; only add **new** dependencies introduced by target
  versions (see New dependencies). When the module is not in the MCA
  either, leave LOC empty and note it in `comment`.
- For a module on disk, use the `odoo-addons-parser` package (PyPI) —
  it analyzes module folders statically, without an Odoo runtime, and
  counts **code** lines per language (pygount-based: comments and blank
  lines are excluded):

```python
from odoo_addons_parser import ModuleParser

code = ModuleParser("/path/to/module", scan_models=False, scan_data=False).code
# {'Python': 541, 'XML': 21, 'JavaScript': 0, 'CSS': 0}
```

  Map `Python` → `loc_python`, `XML` → `loc_xml`, `JavaScript` →
  `loc_js`, `CSS` → `loc_css`. `RepositoryParser` scans a whole addons
  repository in one pass.
- Caveat: the parser walks the whole module folder, so vendored code
  (`static/lib/`, ...) is included in the counts. When a module vendors
  large libraries, note it in `comment` and do not treat the inflated LOC
  as maintained code in the effort rubric.
- Caveat: Python code counting excludes triple-quoted string payloads
  (for example SQL view definitions). Do not replace the parser value with
  `wc -l`; when the excluded payload is material, note
  `loc_python excludes ~N SQL/string lines` in `comment` and account for
  the SQL in the semantic effort.
- Fallback when the package cannot be installed: count per extension
  (`.py`, `.xml`, `.js`, `.css`/`.scss` → css), excluding `static/lib/`
  and `node_modules/`, per module:

```bash
find <module> -name '*.py' -not -path '*/static/lib/*' -not -path '*/node_modules/*' -print0 | xargs -0 cat | wc -l
```

(repeat per extension). If the user-provided input already contains LOC,
keep those numbers.

## Availability resolution

Priority:

1. User-provided input file (see above).
2. The `odoo-mca` MCP server when available (see `mca.md`): scanned
   repositories and branches, module existence per version, migration
   statuses, renames/replacements and PR URLs.
3. Any other API or MCP resource available in the audit environment.
4. GitHub API, last resort: core/enterprise — check `addons/<name>` in
   odoo/odoo and odoo/enterprise for the recent stable branches; OCA —
   check the relevant `OCA/<repo>` repositories; third-party — check the
   upstream remote's branches.
5. Odoo Apps Store for third-party modules with no public source branch:
   check **both catalogs** — `/apps/modules/<version>/<technical_name>` and
   `/apps/themes/<version>/<technical_name>` — and search by the manifest
   name/author. A listing in either catalog counts as available on that
   version; record `Apps Store modules <versions> — source not public` or
   `Apps Store themes <versions> — source not public` in `comment` and use
   0.25 day for a target-version integration. A 404 on one technical-name
   URL is not proof of absence: read the listing's version list and check
   the other catalog before concluding.

An MCA absence is meaningful only for a repository and branch listed by
`repo_list_repositories`; for an unscanned one, fall back to the next
source. Never infer availability from a same-named module in another
repository (e.g. an OCA backport of a removed core module): the column
is `0` for the core module, with the backport as an alternative in
`comment`.

Local source trees are often stale snapshots. Before marking a module
absent or a fork necessary, check the upstream branch and PR state: a
module can be merged upstream but missing from the local checkout, and a
fork can be older than the upstream branch. A merged PR on an old branch
is not proof that later branches contain it — verify the target branch.
Conversely, before planning a port, check whether the target core or a
successor module already provides the feature; an external module can be
obsolete even when no migration branch exists.

The version columns (`18.0`, `19.0`, `20.0`, ...) cover the last 3 stable
Odoo versions at audit time and record whether the module is available
and installable in each — not necessarily the version the project uses.

### Availability encoding (1/0)

`1` means the module is present **and installable** in the scanned
branch, or listed on the Odoo Apps Store (modules or themes) for that
version; `0` means absent or not migrated. The status names below are
analysis vocabulary used to decide the value and the comment, not CSV
values.

| Analysis status | CSV | Comment |
|-----------------|-----|---------|
| `Available` | 1 | empty |
| `To review` | 1, or 0 if only a PR exists | `local modifications — PR <url>` / `PR <url>` |
| `To migrate` | 0 | empty (custom module or dependency without successor) |
| `Removed` | 0 | `removed` or a short alternative |
| `Replaced` | 0 | `replaced by <module>` |
| `Renamed` | 1 where the successor exists, 0 elsewhere | `renamed to <module>` |
| `Unknown` | 0 | `unknown` |

A module present with `installable: False` is not migrated: CSV `0`,
comment empty.

## Disposition before effort

Choose one disposition before scoring the effort:

- **port** — local code or data must be migrated.
- **merge** — fold the module into another local or upstream module.
- **replace** — switch to a successor module.
- **drop** — target core fully covers the feature, the module owns no
  fields, models, tables or data that must survive, and no shim is
  planned.
- **keep** — already valid on the target.

Estimate the work for the chosen disposition. A module replaced by target
core with no local state and no planned shim has
`migration_effort_days = 0`; do not charge manifest/test cleanup,
deployment removal or port work for a module that will be dropped. If a
shim or data migration is required, it is not a drop: use the port,
replace or merge estimate.

No local data is not a discount when the behavior must survive. If the
module's backing model or API is removed or redesigned, estimate the
replacement implementation and its tests; use `drop` only when the
feature is no longer needed or target core fully covers it. If custom data
on a core model must be migrated before the module is dropped, budget that
migration; a drop after data migration is not a 0-day drop.

Before estimating a rewrite, check for a target-core feature and for OCA or
upstream modules in the same domain, including prior branches and open
target-version PRs. Record the alternatives and links in the module report
and, briefly, in `comment`. Do not carry optional custom switches or
settings by default: state whether they are retained or removed.

### External module replaced by core

When target core provides the external module's feature:

- record the replacement in `comment` and keep a data-migration effort
  when existing data must move (for example `notes` → `note`); do not use
  0 if data or a shim remains;
- in the module report, cite the core commit/source and the field mapping;
- at consolidation, add the module to the replaced table in
  `dependencies.md` and adjust the counts;
- if the user asks to record the replacement in the MCA, use the separate
  `odoo-mca-timelines` skill: a `replaced` module timeline from the last
  existing version to the core module. An open target-branch PR that still
  adds a duplicate field is not the successor; the core commit/source is
  the evidence.

### Thin overrides and dependency ports

- **Thin override** — a module of 150 code lines or less that only overrides
  one upstream report or method and has no model, field, data file, ACL,
  JS/OWL or security surface is **0.5 day flat**. Do not apply the
  version-distance multiplier; there is almost no code churn to amortize.
- **Dependency port** — when the module only works with an external parent
  module that has no target-version release, charge the parent port to the
  parent's own inventory row. The custom row charges only its own delta; the
  module report states the exclusion. Never count the same parent port in
  both rows.
- **Non-migration fixes** — pre-existing layout/format bugs, dead code,
  manifest metadata and missing tests are not migration breaks. List them as
  Should-fix/Nit; charge only what the port must change for the module to
  work. A smoke test for a thin override is 0.1–0.25 day, not 0.5.

## Migration effort rubric (to the confirmed target version)

Estimate in days, rounded to the closest 0.25, including the Apps
Store-only integration (0.25d):

1. Base by LOC (python + xml + js + css): under 500 → 0.5d; 500–2 000 → 1d;
   2 000–5 000 → 2.5d; above 5 000 → 5d.
2. Version distance: multiply the base by `1 + 0.25 × jumps`, one jump
   per version between the project's version and the confirmed target
   version (e.g. 17.0 → 20.0: base × 1.75). The multiplier covers
   cumulative code churn to the target; it does not authorise
   intermediate deployments. If the target is blocked, estimate to the
   target and report the dependency blockers separately. Do not
   substitute the highest viable version or add intermediate validation
   days unless the user explicitly chooses a staged plan. Do not apply
   this multiplier to a thin override; use the flat rule above.
3. Semantic breaking deltas: scan the module against the odoo-knowledge
   `versions/<X>.md` files for every crossed version; add 0.5–1d per major
   break found. Count only breaks that require a design or behavioural
   change: a used module/model/feature that is removed, merged or replaced
   (`stock.inventory` → `stock.quant`, `uom.category` removal,
   `procurement.group` → `stock.reference`); an override or call broken by
   a signature/type/return change (`product.template.description` Text →
   Html, `_render_qweb_pdf`, `_fields_view_get` → `get_view`, `_select` →
   `SQL`); a change of semantics not captured by a one-to-one rename
   (`qty_done` → `quantity` + `picked`, `done` → `locked`); raw-SQL/schema
   changes and data migrations; changed workflow/state machines,
   ORM/search/`read_group` semantics, serial/lot/quant behaviour, JS/OWL
   rewrites, REST/API contract changes and security fixes. Do **not**
   charge one-to-one field/method renames, framework/base-class
   data-model changes (`ir.model.access`/`ir.rule` → `ir.access` and
   `ir.access.csv`, `ir.cron` `numbercall`/`doall`,
   `res.groups.category_id` → `privilege_id` when the standard mapping
   applies), base API renames (`Warning` → `UserError`/`ValidationError`,
   `SUPERUSER_ID` import, `fields.datetime`, `@api.model create`), view
   xpath/anchor/sequence changes, settings-view markup, menu/action
   xmlids, asset declarations or test/demo fixture mechanics: they belong
   to the global mechanical sweep (step 4). An upstream model removal or
   semantic replacement that the local code uses remains a break (see
   `mca.md`), but a pure model rename does not. Keep the semantic part
   when the mechanical change loses behavior (ACL override, `Warning` UX,
   cron code migration). Cap the penalty at +5d. Read the intermediate
   version files for cumulative code changes, not as a series of
   deployment targets.
4. Mechanical sweep (global, not per module): patterns a codemod or an
   automated migration handles — `attrs=` → direct attributes, `<tree>` →
   `<list>`, `t-esc`/`t-raw` → `t-out`, `groups_id` → `group_ids`,
   `ir.model.access.csv`/`ir.rule` → `ir.access.csv`, `ir.cron`
   `numbercall`/`doall`, `Warning` → `UserError`/`ValidationError`,
   `res.groups.category_id` → `privilege_id` when the standard mapping
   applies, `self._cr`/`_uid`/`_context` →
   `self.env.*`, UoM/float helpers, `_sql_constraints`, `name_get`,
   `user_has_groups`, hook signatures, `res.config` getters — are
   estimated once for the whole codebase (tooling + review) and recorded
   in the global report. They do not change `migration_effort_days`; list
   their counts in the module report's Mechanical migration notes.
5. Upstream discount: a **project** module with the target column `1` and
   no exception comment is "track upstream": 0.5d. A **clean external**
   module already available on the target is 0d (nothing to port). When
   the target column is `1` but `comment` flags local modifications/PR,
   estimate the merge/review. When the target column is `0` and
   `comment` names a successor/alternative or a PR, estimate the
   migration/merge; `renamed to <module>` is a light dependency switch.
   Modules with local modifications and `custom` modules get the full
   estimate, except a **drop** disposition: a module replaced by target
   core with no local state and no planned shim is 0d.
6. Record the rationale in the module report's Blocking points (which
   deltas drove the number); do not copy it into the CSV `comment`. The
   driver sum must equal `migration_effort_days`, and the report must list
   the excluded work (dependency port, mechanical sweep, pre-existing
   fixes).

Target-only validation: include at most one install/test/upgrade cycle at
the confirmed target. Do not include per-intermediate-version validation
or alternative lower-version estimates in `migration_effort_days`; the
18/19 columns are source evidence only.

Missing tests are not a discount. Add effort to create or rewrite tests
for changed behavior, especially after a model/API replacement; do not
lower the estimate because the module has no existing tests to port.

### External OCA/third-party effort (one column)

Use the same `migration_effort_days` column for external modules; do not
create a separate port column. A missing target PR means a port, not a
review. This is project effort even when the work is contributed upstream.

| External situation | Effort by LOC tier (same four tiers as above) |
|---|---|
| Available on the target version | 0d (track upstream) |
| Apps Store-only, available on target | 0.25d integration |
| Target PR open | 0.5 / 1.0 / 1.5 / 2.0d review + rebase |
| Target PR closed-unmerged | above + 0.5d |
| Previous version available or its PR | 1.0 / 1.5 / 2.5 / 4.0d port (one jump) |
| Two versions behind available or its PR | 1.5 / 2.0 / 3.5 / 5.0d port |
| No target/PR | 2.0 / 3.0 / 5.0 / 7.0d full port |

"Previous version" and "two versions behind" are source starting points
for a direct port to the confirmed target; they are not intermediate
deployment targets and do not add per-version validation days.

For a renamed/replaced module, estimate the successor once; do not count
the old row and the successor row twice. Clean OCA modules get no module
report, but their effort is still in `migration_effort_days`; keep the
per-origin values in this CSV and reference them from the global report.

## Feeding the markdown reports

Module counts, LOC and effort remain in this CSV; the global report
references it instead of duplicating totals or per-module rows. Each module report header (disposition, `1`/`0`
availability and comment, PR, LOC, effort, path) is aligned with its CSV
row and module audit — when the module audit revises a value, update the
CSV row too so the two stay in sync.
Modules with `1` in the target column and no exception comment get a
stub report only — no migration work, they track upstream (the rubric's
upstream discount).
