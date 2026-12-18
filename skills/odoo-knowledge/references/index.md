# Odoo Best Practices — Knowledge Base Index

Single source of truth for Odoo development best practices. Skills reference
these files; they never duplicate the rules.

## Topic files

Read the file matching the task at hand.

| File | Read when... |
| ---- | ------------ |
| `module-structure.md` | Creating a module, reviewing layout/manifest/dependencies |
| `orm.md` | ORM: environment, dates, translations, sudo, transactions, overrides |
| `python.md` | Python style: imports, naming, model layout, idioms, translations |
| `views.md` | Writing or inheriting XML/QWeb views (xpath rules, templates) |
| `web-client.md` | JavaScript, Owl components, SCSS, assets, icons, JS tests and tours |
| `security.md` | Sweep rules: access rules, sudo, public methods, raw SQL, routes/CSRF, XSS, eval, secrets |
| `data.md` | Data files: noupdate records, hooks, per-company records |
| `migration-scripts.md` | Writing migration scripts (`migrations/`), moving records between modules — refactoring or version migration |
| `testing.md` | Writing or reviewing tests (organization and content; running them is project-level) |
| `comments.md` | Writing or reviewing comments and docstrings (usefulness only) |

Controllers and HTTP routes are covered in `security.md`. Reports, wizards
(`TransientModel`), scheduled actions (`ir.cron`) and mail templates have no
topic file: they follow standard Odoo practice — check modern core modules
when unsure.

## Version knowledge

| File | Read when... |
| ---- | ------------ |
| `migrations/common-patterns.md` | Module checks when migrating a module to a new Odoo version |
| `versions/<X>.md` | Old → New delta of the changes introduced in version X; for migrations read every intermediate file between source and target |

## Conventions used in this knowledge base

- Rules are imperative and short, with a one-line rationale when not obvious.
- Rules are correctness/best-practice rules, valid for any Odoo
  codebase: they apply when reviewing community PRs or client
  projects.
- Version delta tables (Old → New) live only in `versions/`; topic files
  may carry short version annotations with a pointer to the matching delta
  file.
- Anything a linter/pre-commit can enforce is not documented: run the tools
  instead of re-deriving their findings.
