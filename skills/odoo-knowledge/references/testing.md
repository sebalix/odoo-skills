# Testing

How Odoo tests should be organized and written.

## Organization

- Tests live in `tests/`, one test class per file: the file is named
  `test_<topic>.py` after the model or behavior under test and holds that
  single class (`test_res_partner.py` for `TestResPartner`).
- One test method per behavior, named `test_<action>__<expected_outcome>`.
- Inherit `BaseCommon` (`from odoo.addons.base.tests.common import
  BaseCommon`) as the default test base — core-provided since 16.0. It
  disables mail noise by default via `DISABLED_MAIL_CONTEXT` (including
  `tracking_disable` and `mail_notrack` through 19.0; only create-noise
  keys in 20.0 — an explicit `tracking_disable=True` remains valid) and
  provides fixtures (`cls.company`, `cls.partner`,
  group refs) and helpers (`_create_company`, `_create_new_internal_user`,
  `quick_ref`, ...). Override `default_env_context()` (18.0+) when
  tracking/mail is the behavior under test; use plain `TransactionCase`
  only when the mail-disabled context or the fixtures do not fit.
- `@tagged('at_install')` is the default; use `@tagged('post_install')`
  only when the behavior needs the module's *installed* state (data across
  modules, mail templates, ...).
- Tests must not depend on each other's data or on execution order;
  share module-specific fixtures and helpers in `tests/common.py`, as
  mixin classes combined with the core base class.

## Test data

- Run tests on a fresh database built by module installs, never on a
  restored production dump: dumps carry production-specific state
  (customer configuration, real records) that makes failures misleading.
- Create the data each test needs; never rely on demo data (not installed
  by default from 19.0 on — see `versions/19.0.md`).
- Build the minimal record set that exercises the behavior: heavy setup
  hides what the test is about.
- Mock external services (HTTP, SMTP, ...): tests never reach the
  network.

## Fake models in tests

- Define test-only models (or test-only fields on an existing model) in
  `tests/` (e.g. `tests/fake_models.py` or `tests/common.py`), never in
  the module's `models/`; module code must not import them.
- Prefer a dedicated test-only model inheriting the mixin under test over
  extending a core model (`res.partner`, ...): its cleanup is a plain
  registry removal, and it sidesteps the existing-model caveats below.
- From 19.0 on, load them with the native registry API;
  `odoo-test-helper` (the pre-19.0 solution) is incompatible with 19.0
  and no longer needed:

```python
from odoo.orm.model_classes import add_to_registry

@classmethod
def setUpClass(cls):
    super().setUpClass()
    from .fake_models import FakeModel

    add_to_registry(cls.registry, FakeModel)
    cls.registry._setup_models__(cls.env.cr, [FakeModel._name])
    cls.registry.init_models(
        cls.env.cr, [FakeModel._name], {"models_to_check": True})
    cls.addClassCleanup(cls.registry.__delitem__, FakeModel._name)
```

- Register after `super().setUpClass()` (the registry is in test mode
  from there on) and always remove the model with `addClassCleanup` so
  later test classes see a clean registry.
- Adding test-only fields to an *existing* model: apply and revert the
  change per test (`setUp`/`addCleanup`), not at class level — model
  change validation runs before `tearDownClass` (odoo/odoo@de056cc) —
  and restore the extended class's `_base_classes__` in the cleanup, as
  core `test_orm` does.

## What to test

- Business logic: computed values, constraint rejections, state
  transitions, business methods — never Odoo core itself.
- Security: read/write attempts from a limited user (ACL and record rule
  enforcement). How to run the step as the restricted user, and the
  env/cache traps, are in `security.md`.
- Regressions: every bug fix ships a test that fails without the fix.
- Assert observable outcomes (field values, raised errors), not
  implementation details.

## Tests that silently do not run

- The test file is named `test_*.py` **and** is imported from
  `tests/__init__.py`.
- The test class is defined in that file: a class only imported into it
  is skipped.
- A test with a typo in its name, or without the `test_` prefix, never
  runs — and nothing warns about it.

## Avoid flaky tests

A flaky test passes and fails on different runs without a code change —
because of races, external services or non-deterministic behavior.

- **SubTest pollution.** The transaction and the ORM cache are not reset
  between subtests, and some decorators (such as `@users`) are
  implemented with subtests. A test that creates a record with a fixed
  login fails on the second run with a duplicate key.
- **Dynamic dates.** Do not depend on `datetime.now()` or
  `datetime.today()`. Fix the date (`@freeze_time` from `freezegun`); a
  frozen Python clock does not move the time the cursor reports, so a
  record created in a `TransactionCase` can keep the real time of the
  test-class start in `create_date`/`write_date`. In 20.0,
  `BaseCase.mock_datetime_and_now` freezes both.
- **External services** are mocked (see Test data above): a slow or down
  service must not fail the test. A test that must use the real service
  (to detect an API change) is tagged `-standard` (skipped by default)
  and `external`, and run separately with
  `--test-tags=external,external_l10n`.

## Tours (JS)

- A tour test only when the JS behavior itself is under test;
  server-side behavior belongs in normal tests.
- One flow per tour; keep it minimal.
- JS unit tests (Hoot, QUnit) and the tour step rules live in
  `web-client.md`.
