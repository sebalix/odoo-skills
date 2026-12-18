# Python

Rules for Python style, naming and idioms in Odoo modules. Everything not
covered here follows standard Python practice and the repository's
pre-commit. Related rules live elsewhere: SQL and injection in
`security.md`, transactions and recordset habits in `orm.md`, comments
and docstrings in `comments.md`.

## Imports

- Let the pre-commit configuration of the repository sort the imports
  (`isort` or its replacement) and keep what it produces. The groups,
  each sorted alphabetically: standard library; known third-party
  libraries; `odoo`; `odoo.addons.*` (rarely, only if necessary); local
  imports in the relative form (`from . import utils`); unknown
  third-party libraries.
- `__init__.py` may keep imports that look unused (`F401`); nowhere
  else.

## Naming and model layout

- A class is UpperCamelCase; a model `_name` is dotted, lowercase and
  singular (`sale.order`, not `sale.orders`). Variables are `snake_case`
  and meaningful — one letter only in a lambda, a loop index or a maths
  expression; constants are `UPPER_SNAKE_CASE`.
- A variable that holds a model is not CamelCase, and is not suffixed
  `_id`/`_ids` unless it holds ids:

```python
res_partner = self.env["res.partner"]
partners = res_partner.browse(ids)
partner_id = partners[0].id
```

- A `Many2one` field ends in `_id`; a `One2many` or `Many2many` ends in
  `_ids`.
- Do not write `string=` on a field when the automatic label (the name
  with underscores as spaces, capitalized) is the label you want.
- A default is a lambda that calls a method, so it can be inherited:
  `default=lambda self: self._default_name()`. A direct function
  reference cannot be overridden.
- Method patterns: `_compute_<field>`, `_inverse_<field>`,
  `_search_<field>`, `_default_<field>`, `_onchange_<field>`,
  `_check_<constraint>`. An action method starts with `action_` and,
  when it works on one record, with `self.ensure_one()`.
- Order inside a model class: private attributes (`_name`, `_inherit`,
  `_description`, `_order`); field declarations; SQL constraints;
  default methods and `default_get`; compute and search methods in the
  order of the fields; constraint methods, then onchange methods; CRUD
  overrides; action methods; other business methods.

## Idioms

- Readability beats concision and cleverness.
- Use list and dict comprehensions, `map`, `filter`, `sum`, and the
  recordset methods (`filtered`, `mapped`, `sorted`): clearer and
  usually faster.
- Raise `UserError`, or a more appropriate class of
  `odoo.exceptions`.
- When a call, dict, list or tuple does not fit on a line, break after
  the opening symbol, indent by four spaces, and end every line with a
  comma, the last one included — adding an element then changes one
  line:

```python
partner_id = fields.Many2one(
    "res.partner",
    required=True,
)
```

- Use a named argument when its meaning is not obvious at the call.
- Prefer `%` with named placeholders (`"%(name)s"`) over `.format()`: it
  translates better and is safer.
- Names, comments and docstrings are in English; user-facing text goes
  through the translation system. Comment and docstring rules live in
  `comments.md`; swallowed-exception rules in `security.md`.

## Translate only static literals

- Translate a literal string and pass the values as arguments, with
  named placeholders when there are several, so translators can
  reorder them:

```python
# good
raise UserError(_("Record %s cannot be modified", record.display_name))
# bad: formats before the lookup, so no exported term matches
raise UserError(_("Record %s cannot be modified" % record.display_name))
# bad: formats after the lookup, so the placeholder is not validated
raise UserError(_("Record %s cannot be modified") % record.display_name)
```

- No concatenation, f-string or `%` inside the call: the translated
  term is keyed on the exact source string.
- Never translate at module or class level: it runs at import, with no
  user language, and silently does not translate. Translate inside the
  method.
- A field value is translated with the `translate` flag of the field,
  not with `_()`. Which translation API to call (`_` or `self.env._`)
  depends on the version (`versions/19.0.md`).

## Check the version before using an API

- Some constructs exist only in some versions. Before writing one,
  check that the Odoo source of the module's version has it (`grep -rn
  "<name>"` in the checkout of that version); the deltas live in
  `versions/<X>.md`. Never use an API the version does not have, and
  never assume a rule from a different version. If you cannot check,
  say that you did not.
