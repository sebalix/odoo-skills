---
name: odoo-mca-timelines
description: >-
  Curate and feed module and code-element timelines into the Odoo MCA
  (Module Composition Analysis) MCP server for a module across Odoo
  versions: find what each model/field/method/data record became using
  MCA scans, OpenUpgrade, Odoo/OCA git history and closed target-branch
  PRs, then create confirmed timelines for [HIGHLY-CONFIDENT] matches
  and drafts for [LESS-CONFIDENT] ones, with source URLs. Use when asked
  to populate or update MCA timelines, or to analyze what a module or
  code element became between Odoo versions.
compatibility: >-
  Requires the odoo-mca MCP server. Uses OpenUpgrade and an Odoo git
  clone when available.
metadata:
  requires-skills: odoo-knowledge
  requires-mcp: odoo-mca
---

# Curate Odoo MCA timelines

Feed the Odoo MCA with module and code-element timelines: confirmed for
high-confidence matches, drafts for uncertain ones. This skill covers the
curation workflow only; load `odoo-knowledge` for Odoo version and
migration rules.

Search order: **MCA scans** (what exists) -> **OpenUpgrade** (explicit
renames and deletions) -> **closed target-branch PRs and Odoo/OCA git
history/source** (explicit rename/replacement statements, code
confirmation and note URLs). In the note, cite the target-branch PR or
commit first, then OpenUpgrade.

## When to use

- Populate or update MCA timelines for a module over a version range.
- Analyze what a module, model, field, method, or data record became.
- Audit existing timelines or find the successor of a removed element.

Not for reviewing a normal code change; use `odoo-review` for that.

## Before you start

Confirm or infer: module and repository (`odoo/odoo` or `OCA/<repo>`),
version range, element types, removal policy, and confidence policy.
Default version range: the oldest and newest MCA versions. Default
confidence: `[HIGHLY-CONFIDENT]` matches are confirmed,
`[LESS-CONFIDENT]` matches are drafts; state explicitly when the user
asks for drafts only. Never modify the user's Odoo checkouts.

Check the environment:

- MCA tools must resolve; their argument semantics and gotchas are
  canonical in `references/mca-tools.md` (the live tool schema is
  authoritative at call time; the catalog may show only a subset, so
  search for the `odoo-mca` tools if a call fails).
- OpenUpgrade branches are readable with `git show` (no checkout
  switch); layout and extraction commands: `references/evidence-sources.md`.
- Commit citations are verified with `scripts/verify_commit.py`,
  `git show`, or the GitHub REST API when no local clone exists
  (`references/evidence-sources.md` §6).
- For a method pass, read `references/method-matching.md` first; the
  helper scripts need Python 3.9+ and a clone that supports
  `git archive`.

## Non-negotiable rules

Each rule has exactly one canonical home; the files below are
authoritative, this list is the checklist.

1. **Confirm only high-confidence evidence; draft the rest.** Canonical
   confidence list: `references/matching-heuristics.md` §7 (fields/data)
   and `references/method-matching.md` Step 4 (methods). Confirmed
   timelines are locked; confirmation is one-way.
2. **Never confirm a cross-module target before the same-module gate.**
   Canonical procedure: `references/audit-report.md` §1. Confirmed
   mislinks can only be fixed in the MCA UI.
3. **Tag every note** `[HIGHLY-CONFIDENT]` or `[LESS-CONFIDENT]`, wrap
   technical terms in `<code>`, end with `<p>Source:</p><ul>…</ul>`, and
   read the note back after creation. Canonical format (sanitizer
   rules): `references/mca-tools.md`.
4. **Cite element-specific sources only.** `apriori.py` covers only
   modules/models, `upgrade_analysis.txt` only models/fields/XML records,
   never methods. Target-branch PR/commit first, then OpenUpgrade.
   Canonical relevance table: `references/evidence-sources.md` §7.
5. **Verify every cited commit against the exact element** (old removed
   or changed, new added) before citing — `git show`,
   `scripts/verify_commit.py`, or the GitHub REST API when no local
   clone exists. Canonical rules: `references/evidence-sources.md` §6.
6. **Filter every search hit by exact identity**: `exact=True` for
   models/fields/methods, the `xml_id` filter (full XML ID) for data.
7. **Deduplicate first**: start from `timeline_state="none"`, page
   `code_list_timelines`/`migration_list_timelines` to `total`, never
   overwrite a confirmed timeline. Canonical procedure:
   `references/matching-heuristics.md` §10 (pagination semantics:
   `references/mca-tools.md`).
8. **Prefer `moved` over `removed`**; create `removed` only for explicit
   deletions or elements with no successor, and report uncertain
   disappearances instead of flooding the MCA. Removal policy:
   `references/matching-heuristics.md` §9.
9. **Do not create timelines for population/reference data** (country,
   state, language, currency, chart templates, tax/report lines,
   generated bundles) or large mechanical sets without per-record
   evidence: report them as datasets. Classification policy:
   `references/matching-heuristics.md` §1 and §9.
10. **Classify methods separately**: OpenUpgrade never lists methods;
    never infer a method rename from a field rename. Canonical method
    pass: `references/method-matching.md`.
11. **One best candidate** per element, ranked by code/data similarity
    then name.

## Workflow

### Step 1 — build the module map

Use `module_search` and `module_get_details` per version; record version,
repository, manifest version, scan commit, and existence.
`migration_get_module_status` and `module_list_versions` are hints, not
evidence. Tool gotchas (empty `modules` entries, duplicate scans):
`references/mca-tools.md`; scan-gap handling:
`references/evidence-sources.md` §1. If the module stops before
the target version, check the OCA repository's later branches for the
module directory and read the closing PR/commit (Step 2); a scan gap is
not a removal.

### Step 2 — create module timelines

Create one timeline per source module at its last existing version:
`migration_create_timeline(module=..., version=..., new_module=...,
timeline_type=..., note=..., confirm=..., repository=...)` — argument
semantics: `references/mca-tools.md` (live schema authoritative at call
time). `confirm=True` only for an explicit rename/replacement with a
`Source:` URL. A module with no successor has no module timeline: report
it.

| Situation | Type |
|---|---|
| 1:1 module rename | `renamed` |
| Module merged into an existing module | `replaced` |
| OCA module absorbed into core | `replaced`; core module as `new_module` |
| Module split (source survives) | no module timeline; `moved` + `next_module` |
| Module deleted with no successor | no module timeline; report |

Before confirming an OCA rename/replacement, search closed PRs on the
target branch (`https://github.com/OCA/<repo>/pulls?q=is:pr+is:closed+<module>`)
and read title, body and comments for explicit statements ("renamed to",
"replaced by", "moved to"); re-verify the PR merge state at creation
time. Full PR evidence rules: `references/evidence-sources.md` §6.

If the target module is not yet scanned at `starting_version`, create the
timeline at the source's last existing version anyway; keep it a draft
unless the rename is explicit, and state the target's first scanned
version and the MCA scan gap in the note (`references/audit-report.md`
§2, `references/evidence-sources.md` §1).

An absorbed module with an explicit `apriori.py` `renamed_modules` /
`merged_modules` entry (`references/evidence-sources.md` §3) is created
confirmed without asking, even during a run focused on another module —
but limit this to the requested version range and the module's direct
lineage; do not expand into unrelated repository-wide sweeps.

A confirmed module timeline resolves **same-name** elements only;
renamed models still need their own timelines. Re-list absent elements
after confirming a module timeline (Step 3). Worked examples:
`references/examples.md`.

### Step 3 — snapshot and classify the absent list

Call `code_list_absent_elements` per module/version; record `total`,
`next_version`, `counts`; page to `total`. Classify each element
(structural / demo / noupdate / override / population-reference) per
`references/matching-heuristics.md` §1 (filter values and `counts`
semantics: `references/mca-tools.md`). Re-snapshot after each
module/model timeline: a confirmed module timeline can expand or shrink
the absent list.

### Step 4 — resolve the absent elements

1. Call `code_get_next_version_element` first: `available` means skip, a
   draft means review instead of duplicating, `unknown` means a scan gap
   — report it, do not create (`references/mca-tools.md`).
2. Build the model rename map from apriori, analysis and migration
   scripts (`references/evidence-sources.md` §3-5).
3. Page through target candidates per `(version, module, element_type)`
   with `exact=True` / the `xml_id` filter; for fields also search by
   name without the model filter, for methods use the scanner's
   `--search-all-models` (`references/matching-heuristics.md` §2).
4. For methods, run the method pass described in
   `references/method-matching.md` after confirmed model lineage is
   applied, passing the confirmed model map to the scanner.
5. For data moved across modules, reconcile the OpenUpgrade target with
   the actual MCA scan — a script can name a different module, or a
   module rename can change the local XML ID
   (`references/evidence-sources.md` §5).

### Step 5 — match candidates

Grouping, normalization and ranking rules (fields by
`(model, field_type, comodel_name)`, methods by `(model)`, data by
`(model, data_type)`; pick the best candidate only):
`references/matching-heuristics.md` §4-5. If the field/method name or
target model changes, use `next_name`/`next_model`. On branch-creation
repos, a commit that only ADDs the element is valid per-element evidence
when the source module never existed on the target branch — see
`references/examples.md`. Element-level timeline types (`moved` /
`removed`, merge, split): `references/matching-heuristics.md` §8-9.

### Step 6 — assign confidence

Canonical lists: `references/matching-heuristics.md` §7 (fields/data)
and `references/method-matching.md` Step 4-5 (methods, including
false-positive guards). Module-level PR confidence:
`references/evidence-sources.md` §7 and `references/audit-report.md` §2.
Confirm `[HIGHLY-CONFIDENT]` matches, keep `[LESS-CONFIDENT]` matches as
drafts for human review.

### Step 7 — create timelines

`code_create_timeline` / `migration_create_timeline` — argument semantics
and gotchas: `references/mca-tools.md` (live schema authoritative at call
time). Before creating: verify the
target exists in the MCA at the actual target version (a target hosted
by another repository, e.g. an OCA element moved into `odoo/odoo`,
requires `next_repository`), verify the source
is still absent, run the same-module gate (`references/audit-report.md`
§1), and verify every cited commit (`references/evidence-sources.md`
§6). Note format: `references/mca-tools.md`; read the note back after
creation. A confirmed timeline can later receive a note-only update
(pass only `note` plus the source identity and repository).

### Step 8 — audit

Run `references/audit-report.md` §2-5 before reporting: every confirmed
move resolves with `code_get_next_version_element`; cross-module targets
pass the same-module gate; no old data XML ID still resolves in the
target; every note has the tag, a `<ul>` Source section and working
URLs; every cited commit touches the exact element.

### Step 9 — report

Report checklist: `references/audit-report.md` §5. At minimum:
per-transition totals, created timelines with id/type/state, method
classification counts, audit findings, and reported/uncertain items.

## Large-module playbook

For `base`, `mail`, `hr`, or a module with hundreds/thousands of absent
elements:

1. Create model timelines first; confirmed model lineage resolves
   same-name fields and methods.
2. Re-list absent fields/methods and record the new snapshot.
3. Map explicit field renames from migration scripts and column renames;
   handle delegated models via the target model's `inherits`
   (`references/matching-heuristics.md` §3).
4. Map data renames/deletions from `_xmlids_renames` / `_deleted_xmlids`
   (`references/evidence-sources.md` §5).
5. Run the method body scan only on the remaining methods
   (`references/method-matching.md`).
6. Page through all data elements and build a full-XML-ID map
   (`references/matching-heuristics.md` §1); create per-record timelines
   only for structural records with element-specific evidence, report
   the rest as datasets.

## Reference map

| Need | Canonical file |
|---|---|
| Tool argument semantics, gotchas, note format, element identity | `references/mca-tools.md` |
| OpenUpgrade/git/PR evidence, source URLs, clone tips, commit verification | `references/evidence-sources.md` |
| Field/data/model matching, confidence list, removal policy, dedup, population data | `references/matching-heuristics.md` |
| Method scanner, statuses, thresholds, false positives | `references/method-matching.md` |
| Same-module gate, audit, report template | `references/audit-report.md` |
| Worked examples from real runs | `references/examples.md` |
| AST scanners | `scripts/method_scan.py`, `scripts/batch_method_scan.py` |
| Commit verification | `scripts/verify_commit.py` |
