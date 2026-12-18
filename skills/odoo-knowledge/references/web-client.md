# Web client

Rules for the JavaScript, Owl templates and SCSS an Odoo addon ships in
`static/src/` and `static/tests/` — Owl components only. Legacy widgets
(code extending `Widget` or `AbstractField`, or the old `odoo.define`
classes) are out of scope: say so when you meet one, and do not apply
these rules to it. What changes between versions (Owl 2 vs 3, icon
markup, the JS test framework) lives in `versions/`.

## File layout

- Group the files of `static/src/` by type, one folder per type, named
  in the plural. A component has a folder of its own, with its
  template, its code and its styles sharing the component name; a
  service is a single file:

```text
static/src/
    components/
        book_list/
            book_list.xml
            book_list.esm.js
            book_list.scss
    services/
        library_service.esm.js
```

- A JavaScript file that is an ES module ends in `.esm.js`.
- Format and lint with the pre-commit configuration of the repository
  (ESLint, prettier) and keep what it produces. Never reformat a whole
  file with a formatter run outside that configuration: with its own
  defaults it reflows every line.
- Never add a minified JavaScript library; third-party libraries go in
  `static/lib/`, unminified, so they can be read and diffed.
- Name classes in UpperCamelCase.

## Patching

Patching Odoo code makes it hard to follow — reading the original no
longer says what runs — and the patch and its target drift apart.

- Look for an extension point first: a registry, a prop, a slot, a
  plugin or a service, a method designed to be overridden. Patch only
  when there is none.
- Patch the smallest thing that does the job, and call the original
  behavior; do not rewrite it.
- Say in a comment which behavior the patch changes and why.
- Do not patch code of your own module: change the code.

## RPC discipline

- Do not make an RPC inside a loop, and do not await a second RPC after
  the first one for the same user action. Send one call for all the
  records (`orm.read` and `orm.write` take a list of ids;
  `orm.webSave` writes and reads back in one call), or add a server
  method that does the whole action and returns what the client needs.
- Each RPC is a network round trip and its own transaction: a loop of
  awaited calls costs one round trip per item, and when the second of
  two sequential calls fails, the first is already committed.
- Calls that are independent and cannot become one server call run in
  parallel (`Promise.all`).
- Order concurrent calls that touch the same state with the helpers of
  `@web/core/utils/concurrency`, never with a promise chain kept by
  hand (after one failed request, no later request is ever sent):
  `KeepLast` when only the last answer matters, as in a search;
  `Mutex` when every call must run one after the other, as in a save.
- Never let `Mutex.exec` wait for a `KeepLast` promise added outside of
  it: once a newer call adds its own promise, the first never settles
  and the mutex stays locked. When calls must run in order and only the
  last answer matters, put the `KeepLast` around the mutex.

## Sorting

- A comparator given to `sort()` or `toSorted()` ends on a unique key
  of the items, usually `id`, when the values it compares can be equal.
  A comparator that is not anti-symmetric, or that returns 0 for two
  different items, gives an order that depends on the engine and on the
  input: rows swap between loads and a test that reads the first item
  fails on one browser or at random.
- Numbers always need a comparator (`(a, b) => a - b`): the default
  sort compares them as strings.

## Icons

- An element that shows an icon carries `role="img"` and either
  `aria-hidden="true"` when the icon is decorative (it repeats the text
  next to it, or the button or link it sits in has its own label — the
  usual case), or `aria-label` — with a `title` for sighted users —
  when the icon alone tells something. No role, or
  `role="presentation"`, does not stop screen readers from reading the
  glyph name.
- An icon that acts as a button is focusable, so it cannot be
  `aria-hidden`: write a real `<button>` with the label, and hide the
  icon inside it.
- The markup that draws the icon depends on the version: Font Awesome
  (`<i class="fa fa-..."/>`) through 19.0, Material
  (`<i class="oi" data-icon="..."/>`) from 20.0 (`versions/20.0.md`).

## Assets and styles

- Every resource a page needs ships in the addon: copy images, fonts
  and libraries into it instead of linking them by URL.
- Prefix every CSS class with `o_<module_name>` (or the main website
  route the module reserves); only the web client itself uses a bare
  `o_`. No `id` selectors; lowercase class names with underscores; flat
  names (`o_element_entry`) over hyper-specific nested ones; use the
  native Bootstrap classes.
- Indent SCSS with four spaces; one declaration per line; order the
  properties from the outside in (`position` first, decorative ones
  last); name SCSS variables `$o-<root>-<element>-<property>-<modifier>`
  and mixins `o-<name>`. Do not define CSS variables on `:root`: SCSS is
  for global design, CSS variables for adapting the DOM in context.

## Derived state

- Avoid getters: a getter hides that a computation runs and only saves
  a pair of parentheses. Write a plain function called from the
  template; from 20.0, `computed` recomputes only when what it reads
  changes (`versions/20.0.md`).

## JS tests

Unit test framework by version: Hoot from 18.0, QUnit in 16.0 and
17.0. Tours are integration tests started from a Python test.

- **Hoot (18.0+)**: test files in `static/tests/` named `*.test.js`, a
  `.hoot.js` file being a module shared by the test run. Declare them
  in the `web.assets_unit_tests` bundle with a glob
  (`"my_addon/static/tests/**/*"`); run at the URL `/web/tests`. Import
  the framework from `@odoo/hoot` (unit tests only) and the DOM helpers
  from `@odoo/hoot-dom` (usable in tours too). Each test file runs in
  an isolated environment wrapped in a `describe` named after its path.
- **QUnit (16.0-17.0)**: test files declared one by one in the
  `web.qunit_suite_tests` bundle, grouped with `QUnit.module(...)`,
  written with `QUnit.test("name", async function (assert) {...})`.
  Never commit `QUnit.only(...)`: it stops every other test from
  running. Use the mock server of `web.tests_assets` instead of a real
  server.
- **Tours**: register in the `web_tour.tours` registry with the steps
  as a function; a step needs a `trigger`, `run` is optional — with no
  `run` nothing is done on the trigger from 18.0 (write
  `run: "click"`; in 16.0-17.0 a step with no `run` clicks). Start the
  tour from a Python test class inheriting `HttpCase`:
  `self.start_tour("/web", "my_feature_tour", login="admin")`.
- **Pair every absence check with a positive one**, on an element that
  only the state under test produces: an absence is true from the
  start, so checked before the code ran it passes, and on a misspelled
  or renamed selector it passes forever. When the element must never
  show, the positive check alone is not enough: wait one more frame
  (`await animationFrame()`) before the absence check, and run the
  test once on the broken code to see it fail — that run is the only
  proof the selector matches real markup.
- **Freeze the time when a test meets a timer** (debounced search,
  autosave, delayed popover): call `freezeTime()` before the action and
  fire the timer with `advanceTime` — Hoot replaces the timers, but
  they keep running on the real clock until the time is frozen
  (`mockDate` does not stop them), so the test passes on a fast
  machine and fails at random on a loaded one. A test that only waits
  for the final state with `waitFor` needs no frozen time, as long as
  no earlier state matches that wait.
