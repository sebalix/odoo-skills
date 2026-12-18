# Data Files

Rules for Odoo data files — only the decisions an agent cannot infer
from Odoo source code, because the source itself is inconsistent. Everything
else (file formats, CSV conventions, demo data placement) follows standard
Odoo practice: check existing modules when unsure.

## Record format

- Indent with four spaces.
- In a `<record>`, put `id` before `model`. In a `<field>`, put `name`
  first, then the value (in the tag or in `eval`), then the other
  attributes (`widget`, `options`, ...) by importance.
- Group the records by model; dependencies between actions, menus and
  views may force another order.
- A record of `ir.filters` sets `user_id` explicitly, so it is clear
  whether the filter is personal or shared; `eval="False"` makes it
  global.

## `noupdate` policy

- Set `noupdate` at the level matching the records' lifecycle: on the
  `<odoo>` root node when the whole file shares one lifecycle, or on
  `<data>` blocks to mix lifecycles within a single file. Do not wrap the
  whole content of a file in a single `<data>` block: `<odoo
  noupdate="1">` is its exact equivalent and the form expected in OCA
  repositories. Records users are expected to own in production are
  noupdate: record rules, sequences, crons, operational defaults — an
  upgrade must never reset user-maintained or system-maintained values.
- Keep code-owned records updateable (no noupdate): activities, server
  actions shipped as features — upgrades must be able to deliver
  improvements to them.
- Mail templates: both behaviors exist in the ecosystem — decide with
  the user.
- `forcecreate` (defaults to `true` in noupdate mode) recreates a record
  the user deleted; set `forcecreate="false"` to respect deletions — rare,
  only for records users may legitimately remove.
- Never rename the xml_id of a noupdate record in the data file alone:
  existing installs keep the old external id and gain a duplicate on
  update. Moving a noupdate record to another module is the exception —
  it requires re-attribution from the receiving module, before its data
  files load; see `migration-scripts.md`.

## xml_id conventions

- A record declared in the current module takes no module prefix in its
  `id`: `<record id="my_record">`, not `<record id="my_module.my_record">`
  (`xml-redundant-module-name` OCA check; applies to `<record>` and
  `<menuitem>`). This includes re-declaring a record defined in another
  data file of the same module (e.g. appending to a many2many declared in
  an earlier file). The module prefix is only meaningful in cross-module
  references: `ref="other_module.some_record"` or
  `ref('other_module.some_record')`.

## Overriding another module's records

- Re-declare the record with its fully qualified id
  (`<record id="stock.location_open_quants" model="ir.actions.act_window">`)
  and only the fields you change; fields you omit keep their stored value.
- Data files set each declared field as a whole value; they never merge
  values. To add a key to an action `context` or `domain`, copy the
  original value and re-serialize it.
- Document the original value in a comment right before the overriding
  `<field>`, not above the whole record:
  `<!-- Original context (stock/views/stock_quant_views.xml): {...} -->`.
  This is the reference that shows, on upgrade, whether the core value
  drifted. Comments inside `<record>` are legal: the loader only reads
  `./field`, and data files pass the RelaxNG schema.

## Init hooks and migration scripts

- `post_init_hook` (runs after data loading): use it for records data
  files cannot express — per-company creation loops, values computed from
  other modules' state, ORM operations across modules.
- `pre_init_hook` (before loading): conditionally skip heavy data or
  verify prerequisites.
- `migrations/{module_version}/{pre,post}-migrate.py`: used when the module
  is already installed in a database to migrate existing data. Scripts run
  for each version step between the installed version and the target.
- Selection rule: hooks and migration scripts are mutually exclusive per
  database. `{pre,post}_init_hook` run only when the module is *installed*
  (absent from the database); migration scripts run only when it is
  *updated* (already installed, version bumped).
- Unknown installation status (e.g. an OCA module release must apply the
  same setup to fresh installs and existing databases): implement the
  setup once in a shared function, called from both the hook and the
  migration script on the same side of the data load
  (`{pre,post}_init_hook` with its `{pre,post}-migrate.py` counterpart).
  The hook functions live in a `hooks.py` at module root, imported as
  functions from `__init__.py` (`from .hooks import pre_init_hook` —
  manifest hook names resolve as package attributes, so importing the
  module alone is not enough); keep
  the shared code in `models/` only when the business code also uses it
  — not only the migration. Make the function idempotent — guard on
  existing records/parameters so databases in any state converge to the
  same result.
- Reusing hook code from a migration script: scripts always receive
  `(cr, version)` while hooks receive `env` (since 17.0 — `(cr, ...)`
  before, see `versions/17.0.md`) — build an env with
  `api.Environment(cr, SUPERUSER_ID, {})` to call the same shared
  function.
- Use `openupgradelib` (`pip install openupgradelib`, then
  `from openupgradelib import openupgrade`) for data work in hooks and
  migration scripts — renames, value mapping, safe deletions. It is a
  pip-level tool, never a manifest dependency, and does not belong in
  business code. Patterns: see `migration-scripts.md`.
