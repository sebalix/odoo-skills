# ORM

Rules for environment, dates and datetimes, translations, sudo, domains,
`Command`, transaction handling, and computed fields. Everything else about
the ORM (decorators, constraints) follows standard Odoo practice: check
modern core modules and `versions/` when unsure.

## Model declaration

- **Model + mixin inheritance requires an explicit `_name`.** With a
  multi-entry `_inherit` (e.g. `["my.model", "my.mixin"]`) and no `_name`,
  `MetaModel` falls back to the **Python class name** →
  `ValueError: The _name attribute MyClass is not valid` at `_auto_init`.
  Single-string `_inherit` without `_name` extends in place and is fine.

## Environment

- Always access through `self.env` (`self.env.cr`, `self.env.uid`,
  `self.env.context`); the legacy attributes (`self._cr`, `self._uid`,
  `self._context`) are removed — see `versions/`.
- Never mutate a context or environment in place: build a new one with
  `with_context()` / `with_user()` / `sudo()` and use that recordset.
- Propagate context with `with_context(...)` and prefix the keys that are
  specific to a module: a stray `default_<field>` in the context leaks
  into unrelated `create` calls.

## Dates and datetimes

- Stored `Datetime` values are naive UTC; keep calculations naive and
  convert to the user timezone only for display. `Date` values are naive
  dates.
- Use the field-class helpers instead of raw `datetime` / `relativedelta`:
  `fields.Date.today()`, `fields.Datetime.now()`,
  `fields.Date.to_date()` / `to_string()`,
  `fields.Datetime.to_datetime()` / `to_string()` (`from_string` is the
  deprecated alias), and `fields.Date.add()` / `subtract()` /
  `fields.Datetime.add()` / `subtract()` for relative shifts.
- Use `fields.Date.start_of()` / `end_of()` and
  `fields.Datetime.start_of()` / `end_of()` for period boundaries (on the
  field classes since 18.0; `odoo.tools.date_utils.start_of()` /
  `end_of()` otherwise).
- Convert a stored value to the user timezone only for display with
  `fields.Datetime.context_timestamp(record, value)`, and use
  `fields.Date.context_today(record)` for the user's current date.

## Translations

- Never pre-join a collection into a translated message
  (`", ".join(items)`, `" and ".join(items)`): the separator and final
  conjunction are language-specific. Keep a placeholder in the msgid and
  pass the collection itself; use the framework's localized list
  formatter where available (`format_list`, or `env._` on 19.0+) — see
  `versions/` for the API per version.

## Command

- Write relational fields with the `Command` helpers
  (`from odoo import Command`, available since 15.0; the class moved
  to `odoo.orm.commands` in 19.0 but the import stays the same):
  `Command.create(vals)`, `Command.update(id, vals)`,
  `Command.delete(id)`, `Command.link(id)`, `Command.unlink(id)`,
  `Command.clear()`, `Command.set(ids)` — never raw `(6, 0, [...])`
  tuples in new or migrated code. Exceptions: tuples are the only
  option on 14.0 and earlier, and remain required over RPC
  (helpers are not serializable).
- Helper → raw tuple, to recognize and replace when porting:
  `create` → `(0, 0, vals)`, `update` → `(1, id, vals)`,
  `delete` → `(2, id, 0)`, `unlink` → `(3, id, 0)`,
  `link` → `(4, id, 0)`, `clear` → `(5, 0, 0)`,
  `set` → `(6, 0, ids)`.
- When reading commands (e.g. inspecting `vals` in a `write`
  override), compare the first element against the constants
  `Command.CREATE`, `Command.LINK`, ... instead of magic numbers.

## Domains

- When a domain filters a relation by company and shared (company-less)
  records are valid, keep them reachable with the compact form
  `[('company_id', 'in', [company_id, False])]`. Do not drop the `False`
  (shared records disappear from the selection), and do not spell out
  the equivalent `['|', ('company_id', '=', False), ('company_id', '=',
  company_id)]`.
- Since 19.0, domains have a dedicated object:
  `from odoo.fields import Domain`. Build one from a list
  `Domain([...])` or a single condition `Domain('field', '=', value)`,
  and combine with `&`, `|`, `~`; `Domain.AND` / `Domain.OR` replace
  `expression.AND` / `expression.OR`, `Domain.TRUE` / `Domain.FALSE`
  replace `TRUE_LEAF` / `FALSE_LEAF`. Objects are immutable, and plain
  lists/tuples are still accepted wherever a domain is expected — they
  remain the only option on 18.0 and earlier.

## Query object

Since 17.0, `_search()` returns a lazy `Query` object (defined in
`odoo/tools/query.py`, moved to `odoo/orm/query.py` in 20.0) instead of a
list of ids. Nothing hits the database until the query is needed.

- Get one: `query = self._search(domain)` (access-checked), or
  `records._as_query()` to build one from an existing recordset.
- Inject it in a domain instead of fetching ids in Python:
  `[('id', 'in', query)]` — the ORM generates a SQL sub-select (and injects
  the memoized ids when already known).
- Turn it back into a recordset with `self._fetch_query(query, field_names)`
  (fields prefetched; this is what `search_fetch` uses internally).
- Tweak before execution: `query.limit`, `query.offset`,
  `query.order = ...`; check cheaply with `query.is_empty()`.
- In `_search` overrides, modify and return the `Query` — do not force it
  into a list of ids and search again.

## Computed fields

Non-obvious behaviors verified against the Odoo source (18.0) — do not
improvise here:

- **Non-stored computed fields are not searchable.** Without a `search=`
  implementation, the ORM logs
  `"Non-stored field X cannot be searched"` and **silently drops the domain
  leaf** (dummy leaf): filters and searches return wrong results without any
  crash. If the field must be searchable, either store it, or implement
  `search="_search_x"` returning a domain — the usual shape is raw SQL
  collecting the matching ids, then `[('id', 'in', ids)]`
  (see `_search_inherit_ids` in odoo/repository for the pattern).
- **Recomputation does not cascade.** Records are *protected* while a
  compute runs: the assignment in `Field.__set__` skips the `modified()`
  propagation for them ("no business logic, no recomputation"), and
  `env.add_to_compute(field, records)` marks only `field` itself, never its
  dependents. A manual refresh of a stored computed field must therefore
  also call `records.modified([field.name])` to mark the dependent fields —
  the automatic cascade only happens from real `write()` calls, where the
  trigger tree marks the whole transitive dependency chain at once.
- **Extending a compute's dependencies**: override the compute method in the
  inheriting model with additional `@api.depends(...)` — Odoo **unions** the
  dependencies of every implementation found in the MRO
  (`Field.get_depends` → `resolve_mro`). The `depends=[...]` field parameter
  takes priority over the decorators, when set.
- Computed fields are `readonly` by default. Writing a stored computed field
  requires an `inverse` (or `readonly=False`); the canonical way to force a
  recomputation is `env.add_to_compute(field, records)` followed by
  `env.flush_all()` — not a manual write.

## Recordset and performance habits

- A recordset is a boolean: write `if records:`, not
  `if len(records) > 0:`. No record found is an empty recordset, never
  `None` (`return self.env["library.book"]`); `env.ref(xmlid,
  raise_if_not_found=False)` does return `None` — test it before use.
- Do not read a non-relational field on a multi-record set (it raises):
  iterate, `mapped`, or guard the single-record assumption with
  `self.ensure_one()`.
- `_order` ends with a field that is unique per record, usually `id`
  (`sequence, id`, `date desc, id desc`): the ORM adds no tiebreaker, so
  records equal on every `_order` field come back in whatever order
  PostgreSQL picks — a paged list then shows a record on two pages and
  none on another, and `records[0]` differs between runs. When records
  come back in a random order, add the tiebreaker; do not change the
  test so it stops reading the order.
- A method that changes a state sets a fixed state, named by the method
  (`action_confirm`) or with one method per direction
  (`action_publish` / `action_unpublish`). No method reads the current
  value to write its opposite: a double click or a retried call undoes
  the first one. The rule is for new methods; an existing flip method
  keeps its behavior.
- `@api.onchange` only works in the UI form: never rely on it for data
  integrity. Enforce invariants with `@api.constrains` or SQL
  constraints, declared the way the version expects (`versions/`).
- Batch the ORM calls: one `search`, `search_count`, `_read_group` or
  `create` for the whole collection — an ORM call inside a loop is one
  query per iteration. Iterate the recordset, or `browse` all the ids
  at once, so the ORM prefetches each field for the whole set; a
  `browse(id)` loop in Python defeats the prefetch.
- Put conditions in the search domain, not in `filtered()` on the
  result; pre-map results into a dict instead of nested loops, and use
  a `set` for membership tests. A loop that only computes in memory on
  fields already read is fine.
- Do not read an x2many that can grow without bound over the life of
  the record (messages, followers, logs) to count, test or slice it:
  reading it loads every id and keeps it in cache, so the cost grows
  with the age of the record — it passes the tests and degrades on old
  databases. Ask the comodel instead: `search_count` to count, `search`
  with a `limit` to take a few, `_read_group` for a count per record.
  A small x2many (tags, term lines), or one the code needs whole
  (copying a record with its lines), is read directly.
- Delegation inheritance (`_inherits`) inherits fields, not methods:
  avoid it when you can.
- A method that another module overrides goes in its own small method;
  do not split code for extension points that do not exist yet.
- Never use `odoo.http.request` in models: it does not exist in crons,
  RPC, tests or the shell. Pass what the model needs from the
  controller.

## sudo

- `sudo()` only where privileged access is genuinely required, and as
  narrow as possible: latest possible call, smallest recordset.
- Never return a sudo-ed recordset to the web layer (actions, views,
  controllers).
- Prefer `with_user(...)` when the need is a specific user rather than
  bypassed rights.
- Security implications of `sudo` misuse: see `security.md`.

## Transactions

- `cr.commit()` is forbidden in business code: it breaks rollback-on-error
  and partial module upgrades. Justified only in standalone scripts with
  explicit, documented batching.
- Flush pending ORM writes (`flush()`) before raw SQL that reads or
  writes tables the ORM may have modified in-flight.
- Use `with self.env.cr.savepoint():` for error-tolerant partial work
  inside a larger transaction.

## Overrides

- Every override calls `super()` and returns its result.
- Exception: never rewrite the body of an override that predates the
  current change just to add `super()`; leave it and mark it
  `# Full override (no super())`.
- Overrides do not repeat the docstring of the overridden method: the
  base owns the documentation — override-specific, non-obvious notes
  go in comments.
- A field re-declared only to tweak attributes (`groups=""`, `readonly`,
  ...) carries a comment starting "Override to ..." stating what is
  changed and why — the bare declaration is meaningless without its
  intent.
