# Security

Rules for the security mistakes an agent is likely to make and the
ecosystem's own code does not consistently answer. ACLs, record rules, and
controller auth follow standard Odoo practice: check modern core modules
when unsure.

## How to use this file

When writing code, apply the sections below. When reviewing or auditing,
sweep the code for each pattern in the table and judge every hit against
its section — a hit is not a finding by itself; the section says what
makes it one.

| Sweep for | Judge against |
| --- | --- |
| `sudo(`, `with_user(` | [sudo and the web layer](#sudo-and-the-web-layer) |
| `Command` payloads in a sudo'd write | [sudo and the web layer](#sudo-and-the-web-layer) |
| public (non-`_`) model methods | [public methods are RPC surface](#public-methods-are-rpc-surface) |
| `related=` field definitions | [related fields read with sudo](#related-fields-read-with-sudo) |
| `cr.execute`, `%`/`.format`/f-strings near SQL | [raw SQL](#raw-sql) |
| domains built from request/RPC values | [domains from user input](#domains-from-user-input) |
| `ir.config_parameter`, key/token/password fields | [secrets](#secrets) |
| access rows, record rules, `security/` files | [access rules](#access-rules) |
| `create()`/`write()` overrides reading `vals` | [validate `vals` in create overrides](#validate-vals-in-create-overrides) |
| `groups=` field attributes | [field-level access](#field-level-access) |
| `cr.commit(`, `cr.rollback(` | [never commit the transaction](#never-commit-the-transaction) |
| bare `except` blocks, `except ...: pass` | [do not swallow errors](#do-not-swallow-errors) |
| `@http.route`, `csrf=False`, GET routes that write | [routes, auth and CSRF](#routes-auth-and-csrf) |
| `t-raw`, `Markup(`, `innerHTML`, `markup(` | [XSS](#xss) |
| `eval(`, `exec(`, `pickle`, `getattr(`/`setattr(` | [eval, pickle and dynamic names](#eval-pickle-and-dynamic-names) |
| `open(` on a computed path | [file paths](#file-paths) |
| secret/token compares with `==`, mutable default args | [constant-time compares and hygiene](#constant-time-compares-and-hygiene) |
| security behavior without a restricted-user test | [test access as the restricted user](#test-access-as-the-restricted-user) |

## `sudo` and the web layer

- Never return records fetched with `sudo()` through a controller, action
  or view: record rules are bypassed, and the leak is silent.
- In a web context, search with the current user's env; escalate to
  `sudo()` only for a specific, justified write, then come back to the
  user env for anything returned to the client.
- A sudo write with raw `Command` payloads in vals executes with sudo on
  the comodel: whitelist command lists like any other user input.
- Usage mechanics of `sudo()` live in `orm.md`.
- Never use `sudo()` to silence an access error, and review each use
  twice in controllers and public methods: for each, make sure an
  attacker controls no part of the model, the record, the field or the
  domain being read, created, written or searched.
- A `with_user` or `with_company` switch must be intentional, never
  driven by request values.
- Avoid a sudo-computed `related` field onto `ir.attachment`: an
  attacker-chosen `attachment_id` becomes an arbitrary file read. Use a
  plain `Binary`, or create and search `ir.attachment` so its access
  rights apply.

## Public methods are RPC surface

- Any non-`_`-prefixed model method is callable via RPC with
  attacker-chosen arguments — access rules apply to CRUD, not to method
  calls. Prefix methods with `_` by default; drop the prefix only for
  genuine external entry points, and validate inputs there.

## Related fields read with sudo

- `related` fields are sudo-computed by default (`related_sudo=True`):
  a user-writable `Many2one` pointing at arbitrary records plus a related
  field through it reads the target value with elevated rights. Set
  `related_sudo=False` on chains reaching sensitive data.

## Raw SQL

- Prefer the ORM: raw SQL skips access rules, translations, cache
  invalidation and `active` handling, and is harder to read and less
  secure. When SQL is unavoidable, parameterize every value
  (`cr.execute("... %s", (val,))`); never interpolate. The trap is
  sorting/paging: `ORDER BY` and `LIMIT` cannot take parameters —
  whitelist the accepted values (column names, direction) before
  interpolation.

## Domains from user input

- Never concatenate a user-provided domain onto one that gates access:
  an injected `['|', ...]` widens what the caller can reach. Extend
  domains by combination, or validate the user-supplied keys strictly.

## Secrets

Two-tier policy:

- **General secrets** (database-global: database URLs, shared API
  tokens) go in `ir.config_parameter`. It is readable only by
  `base.group_system` and its getters enforce read access — acceptable
  for shared configuration secrets.
  Reading a parameter from user-context code requires `.sudo()`.
- **Company-dependent or process-dependent secrets** (per-company
  credentials, per-backend tokens) go in a field on the record they
  belong to: `groups=` restricted to the administering group, with
  `widget="password"` in views.

## Access rules

- A model with no row granting access is inaccessible to users: never
  rely on obscurity, and never leave a new model without its `security/`
  entries.
- Flag any create, write or delete granted to everyone, to portal users
  or to the public user; scrutinize even read grants on a model with
  personal or business-sensitive data.
- A restriction that covers only some operations leaves the others to
  the grants alone: access is checked per operation, so a read-only
  restriction does not stop a write that a grant allows. Cover every
  operation that needs restricting.
- Group rules add up (a record is allowed when any of the user's group
  rules matches); only global rules — no groups — apply to everyone,
  and all of them must match. A sensitive model needs a global
  restriction by domain, not only grants; a multi-company model needs a
  global company restriction.
- A module that adds a manager or admin group to `base.default_user`
  in a file that is not `noupdate` re-adds it on every update, so new
  users get it even after an administrator removed it. Grant such
  groups to named users, or once in a `noupdate` record or a
  `post_init_hook`.
- How the rules are written depends on the version: `ir.model.access.csv`
  rows plus `ir.rule` records through 19.0, the merged `ir.access.csv`
  in 20.0 (`versions/20.0.md`).

## Validate `vals` in create overrides

- A `create` override that checks `vals` before `super().create()` can be
  bypassed: the ORM adds values after that code runs — the context
  `default_<field>` keys, the `ir.default` records (any internal user
  can set their own), `default_get` overrides and field defaults. A
  caller refused `field_id` in `vals` passes `default_field_id` in the
  context instead.
- Do the check on the values after the defaults are added: in 20.0,
  override `_prepare_create_values` and check what its `super()`
  returns; in earlier versions, place the check inside `create` after
  `_add_missing_default_values`.
- A check after `super().create()` is too late: the record exists, and
  a caller that catches the `AccessError` keeps it.
- Check the value, not its presence: values reaching the check hold the
  field defaults, so `if vals.get('field_id'):` also refuses a create
  the caller did not target. Check which record it is, and whether
  this user may set it.
- `write` adds no defaults: it has no such gap.

## Field-level access

- The `groups` attribute of a field removes it from the views and from
  `fields_get`, and makes a direct read or write raise. Use it on
  sensitive fields; never rely on the view alone to hide them.
- Passwords and API tokens: restrict to `base.group_system` — a token
  field on a model with a permissive access row is readable by any user
  through `search_read`. In 20.0, `groups=fields.NO_ACCESS` hides the
  field from everyone, administrators included (`versions/20.0.md`).

## Never commit the transaction

- A mid-call `cr.commit()` or `cr.rollback()` can leave an action done
  that a security check had refused, on partial data a later error can
  no longer undo. The rule and its narrow exceptions are in `orm.md`
  (Transactions); from the security side, a commit outside a cursor
  the code opened itself, without a comment saying why it is safe, is a
  finding.

## Do not swallow errors

- `except ...: pass` goes on as if nothing failed, and can swallow the
  `AccessError` or `ValidationError` that was the check. Catch the
  specific exception over the smallest block.
- If ignoring an exception is really safe, log it with the reason:
  `_logger.debug("why this is safe", exc_info=True)`.

## Routes, auth and CSRF

- Match `auth=` to the exposure: a `public` or `none` route must not
  expose internal data or do a privileged write.
- A route that writes uses `methods=['POST']` and keeps CSRF on;
  `csrf=False` only for a dedicated webhook. JSON-RPC routes have no
  token by design — the JSON content type is their protection.
- A state change on a GET route is a CSRF hole: a crafted link or an
  auto-submitted form performs it as the logged-in victim.
- A template that posts a form includes
  `<input type="hidden" name="csrf_token" t-att-value="request.csrf_token()"/>`.
- Route `type` names for JSON vary by version (`versions/19.0.md`).

## XSS

- Render with `t-out`, which escapes. `t-raw` prints raw HTML (removed
  in 20.0): every use is a finding unless the value is proven escaped.
- The raw-HTML path is a `markupsafe.Markup` value reaching `t-out`.
  Build HTML by wrapping literals in `Markup` and formatting user
  content into them — `Markup` escapes what it formats. An f-string
  defeats that: `Markup(f"<p>{x}</p>")` is unsafe,
  `Markup("<p>{x}</p>").format(x=x)` is not.
- JavaScript sinks: `el.innerHTML`, `insertAdjacentHTML`, Owl `markup()`
  on a non-literal. Never give them a string a user influences; escape
  it, use the escaping tagged-template form of `markup`, or render
  with `t-out`.
- Escaping (text to code) is always required when data meets code, even
  trusted data; sanitizing (code to safer code) is for untrusted code
  only, and works only after escaping.

## Eval, pickle and dynamic names

- Never use `eval` or `exec`. Parse data with `json.loads()` or
  `ast.literal_eval()`; at worst `safe_eval` with a narrow namespace,
  only for trusted privileged users — it still gives broad capabilities.
- Never unpickle data you do not fully control: loading it runs
  arbitrary code. Exchange and store data with `json`.
- Do not read or write a field by a dynamic name with `getattr` or
  `setattr`: it exposes `__class__`, then `__globals__`, then
  `__import__` — remote code execution. Use `record[name]`, and still
  validate the record and the field name.
- A public model method that returns a rich object (a backend handle, a
  key) is callable from `safe_eval` code such as server actions and
  automation rules, which can walk the result's single-underscore
  attributes. Keep such logic in a module-level function, or give the
  method a double-underscore name, which `safe_eval` cannot reach.

## File paths

- Never call the builtin `open()` on a path anyone can influence: it can
  read or write any file of the host. `odoo.tools.file_open()` limits
  access to the addons paths and the Odoo root — use it for module
  files (it is a path limit, not a write protection).

## Constant-time compares and hygiene

- Compare a secret or a token with `odoo.tools.consteq`, not `==`:
  string comparison stops at the first difference and leaks it through
  timing. Better still, look the token up with a database search.
- No mutable default arguments (`def f(x, vals=[])`): the value
  persists between calls and accumulates data.

## Test access as the restricted user

A security feature without a test run as the restricted user is
unproven — tests run with full rights by default, which hides the
access errors real users hit.

- Run the step as a user with the lowest permissions that can do the
  action: create one with `new_test_user` and switch with `@users(...)`
  or `with_user`.
- A record kept in a class attribute carries its own env (user, cursor,
  context, sudo state); switching the test user does not switch it, so
  a read on it still runs as the setup user and the test passes on
  code that fails in production. Bring it into the test environment
  first: `record.with_env(self.env)`.
- Invalidate the ORM cache right before the restricted step: a field
  already in cache is returned without checking access, and the setup
  leaves in cache what it created (`env.invalidate_all()`, or
  `invalidate_cache()` before 17.0).
- Test the refusal too: assert that the forbidden operation raises
  `AccessError`, not only that the allowed one works.
