---
name: odoo-knowledge
description: >
  Knowledge base of rules and conventions for Odoo development — module
  structure, models and ORM, views, security, data files, migration
  scripts, testing, and version deltas. Use for ANY task that touches Odoo
  code, before writing, changing, or reviewing it: models, fields, views,
  manifests, security files, data files, migration scripts, tests, version
  migrations, and module refactorings such as moving records between
  modules. Also load for tasks mentioning OpenUpgrade, OCA module ports,
  `__manifest__.py`, XML IDs, or QWeb/Owl code.
compatibility: Standalone knowledge base; no skill dependencies.
---

# Odoo knowledge base

The reference files are authoritative. Before writing, changing, or reviewing
Odoo code, read the file matching each area you touch — do not improvise
conventions.

| Area you touch | Read |
| -------------- | ---- |
| Module layout, manifests, dependencies | `references/module-structure.md` |
| Models, fields, computed methods, ORM, translations | `references/orm.md` |
| Python style, imports, naming, model layout | `references/python.md` |
| XML/QWeb views (forms, lists, templates, inheritance) | `references/views.md` |
| Web client: JavaScript, Owl components, SCSS, assets, JS tests | `references/web-client.md` |
| Access rights, record rules, raw SQL | `references/security.md` |
| XML data files, noupdate, demo data | `references/data.md` |
| Migration scripts (`migrations/`), moving records between modules | `references/migration-scripts.md` |
| Tests | `references/testing.md` |
| Comments and docstrings (usefulness, refactoring) | `references/comments.md` |

When unsure which area a task touches, read `references/index.md` first — it
maps the topic files.

Version guidance — the `references/versions/<X>.md` files are migration
deltas (Old → New into version X), not rule sets for version X:

1. Determine the target Odoo version first (manifest `version`, branch name,
   or the `odoo/odoo` git remote) — it decides which rules apply.
2. For greenfield work targeting version X, read the delta for X
   (`references/versions/<X>.md`) for the APIs it introduced, plus the
   topic files above.
3. For migrations between versions, read
   `references/migrations/common-patterns.md`,
   `references/migration-scripts.md`, plus every intermediate
   `versions/*.md` between source and target.
