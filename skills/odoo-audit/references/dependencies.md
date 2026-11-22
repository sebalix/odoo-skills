# External and new dependency readiness

Optional appendix for a project split across repositories. Use it when
the installed module set contains external modules (OCA/third-party) or
when target-version manifests add dependencies that are not installed.

The inventory CSV remains the source of truth: this appendix aggregates
its external and new-dependency rows and explains the migration gate.
This appendix owns the external readiness figures — availability,
migrated-module counts, PR counts and external effort. Do not repeat them
in `README.md`; external status changes on every upstream PR.

When installed modules come from several source trees, forks or vendors,
add a source reconciliation appendix (`external-sources.csv`) and an
exception report (`external-audit.md`): one row per installed external
module with its authoritative source path/commit, duplicate candidates
and local-patch status. Keep this traceability out of the inventory CSV.

## Inputs

- The installed external modules (from the installed list/instance
  export). They are inventory rows with no module report.
- New non-core dependencies introduced by target-version manifests,
  found by the recursive scan in `module-inventory.md`; they are
  inventory rows with `comment = New - required by module X`.
- Availability/installability and migration PRs from `mca.md` or the
  GitHub fallback.

## Summary

```text
| 18.0 | 19.0 | 20.0 | Installed external modules |
|---|---|---|---|
| 1 | 1 | 1 | ... |
| 1 | 1 | 0 | ... |
| 0 | 0 | 0 | ... |

- 20.0 migrated: X / N
- 19.0 migrated: X / N
- 18.0 migrated: X / N
- Not migrated on any target version: X / N
- Replaced (no port needed): X / N
- Renamed (follow successor): X / N
- New dependencies required by target versions: X (of which not migrated: Y)
```

Keep installed external modules and new dependencies as separate
denominators; do not merge them into one misleading count.

## Tables

### Direct project dependencies that block the target

```text
| Dependency | Used by | 18.0 | 19.0 | 20.0 | PR | Upstream |
|---|---|---|---|---|---|---|
```

### Installed external modules

```text
| Module | dep_lvl | Source | Origin / upstream | Local patch | 18.0 | 19.0 | 20.0 | PR | Effort | Owner | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
```

`Source` is the 14.0 source path/commit; `Origin / upstream` is the
current/latest repository and may be newer. `Source`, `Local patch` and
`Owner` are optional when the project uses a single upstream per module;
they are required when several source trees, forks or vendors are involved.
`dep_lvl` is always useful for migration
ordering: 0 = standard/enterprise, 1 = non-standard leaf, N = 1 + max(level
of direct non-standard dependencies). `Effort` is the module's
`migration_effort_days`; clean OCA modules with no target PR are port work,
not 0 days.

### New dependencies required by target versions

```text
| Module | dep_lvl | Required by | Source | 18.0 | 19.0 | 20.0 | PR | Effort | Status |
|---|---|---|---|---|---|---|---|---|---|
```

### Unknown / not scanned

List third-party modules absent from the scanned repositories. Their `0`
is **unknown**, not evidence of absence; the comment says so.

## Rules

- `1` = present and installable (migrated); `0` = absent or not migrated
  (`installable: False` is normal and not a separate finding).
- The 18.0/19.0/20.0 columns are availability evidence only. They do not
  define a deployment sequence: port external modules directly to the
  confirmed target and do not add intermediate validation days.
- A renamed module follows its successor's availability; a replaced
  module stays `0` with `replaced by ...` and needs no port.
- `PR` is the last open (or closed-unmerged) migration PR for a version
  above the highest available one, formatted `<version>: <url>`; merged
  PRs and PRs for available versions are excluded.
- New dependencies: non-core only unless the user asks otherwise; add
  them recursively from target manifests (or from an App Store-only
  module's target-version Community Apps Dependencies list), skip the
  existing installed tree, and merge multiple requirers into
  `modules X, Y`.
- Clean upstream modules already available on the target are 0 days and
  track upstream. A clean OCA module with no target version/PR is a port,
  not a review: estimate it in `migration_effort_days` with the inventory
  rubric (one column, no separate port column).
- Forks, vendor code and local patches are estimated on their **delta**,
  not on the whole module.
- For third-party modules, check the Odoo Apps Store before writing
  `no upstream` — both the `/apps/modules/` and `/apps/themes/` catalogs.
  A target-version listing counts as available (`1`) with 0.25 day
  integration; an older listing is a vendor upgrade/port, not a public
  branch. Record which catalog was used; a 404 in one catalog does not prove
  absence.
- A fork is not automatically port work: check whether the upstream
  merged the delta or the target core now provides the feature. If it is
  obsolete, drop it and use a one-line `replaced by ...` / `removed`
  status.
- The `Local patch` / status text names the local delta or technical
  debt (what is missing upstream), not the upstream PR history.
- External modules with a local patch/fork/vendor origin get an
  exception report; clean external and new-dependency rows get no module
  report unless project-owned and on disk.
- Keep the appendix tool-agnostic: no MCA/tool names, cite upstream
  module, version and URL.

## Port gate

The appendix feeds the global report's dependency gate:

- installed external modules not migrated on the target;
- new dependencies not migrated on the target;
- renamed/replaced modules that need a dependency switch;
- obsolete forks whose delta is already upstream/core (drop, no port
  effort);
- unknown modules to verify upstream, including the Odoo Apps Store for
  third-party modules in both the modules and themes catalogs (a
  target-version listing counts as available, with 0.25 day integration);
  for an App Store-only module, also add the target version's Community Apps
  Dependencies to the new-dependency scan.

These are additional migration work; do not hide them in the per-module
custom-code effort. Estimate upstream/third-party port work separately.
This appendix is the source for the external effort totals and per-group
split; do not repeat those totals in the global report or
`external-audit.md`.
