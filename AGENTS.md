# AGENTS.md

Conventions for agents working on this repository — its skills and
knowledge base. (The skills themselves target Odoo projects; this file
targets work on the repository itself.)

## Knowledge base style

- Rules are imperative and short, with a one-line rationale when not
  obvious.
- Topic files open with a one-line scope statement, usually
  `Rules for ...`; most close it with an "everything else follows
  standard Odoo practice" line pointing at modern core modules or the
  relevant `versions/<X>.md` delta.
- Version delta tables (Old → New) live only in
  `references/versions/<X>.md`; topic files may carry short version
  annotations ("since 18.0") with a pointer to the matching delta file.
  Patterns shared by same-version refactoring and version migration live
  in topic files (e.g. `migration-scripts.md`), not under `migrations/`.
- Wrap lines at ~76 chars, and never break inside a backtick span.
- Cross-references use paths relative to `references/` (e.g. `orm.md`,
  `migrations/common-patterns.md`).

## New reference file checklist

Register a new reference file in all three places:

1. `skills/index.json` — the skill's `files` list
2. `references/index.md` — topic table row
3. `skills/odoo-knowledge/SKILL.md` — routing table row

The SKILL.md routing table and the `references/index.md` topic table
describe the same files: edit them together and keep their descriptions
aligned.

## Skills

- Skills describe workflows (when and how to apply the knowledge); the
  rules themselves live only in the `odoo-knowledge` references — never
  duplicate a rule in a skill.
- A skill's `description` frontmatter is what triggers its selection:
  keep its task keywords current.
