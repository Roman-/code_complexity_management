# Coupling audit: whole repository (flask, HEAD 49eeccce)
Scope: whole repository, 83 .py files (under the 200-file limit, so no sampling) · History: 57 commits in 12 months (26 touch `src/`, 50 by one maintainer) · Files read: 16 · Not audited: docs/, examples/ beyond an import grep, CI config, Quart and extensions (other repositories)

The history is only just past the ~50-commit floor, and most of it is dependency and CI bumps. Treat the volatility labels below as weak evidence.

## Findings, most costly first

### 1. How to find `g` and the current request in Flask's own context: `flask.sansio` ↔ `flask.templating` (and every sansio consumer)
- Ends: `src/flask/sansio/scaffold.py:19` and `:184` ↔ `src/flask/templating.py:21-33`
- Knowledge: the sans-IO base class gives every app and blueprint a default template processor. That processor finds `g` and `request` by reading Flask's own context variable, an `AppContext` with `.g`, `.has_request` and `.request`. Other implementations have their own contexts, so they don't have this one.
- Strength: intrusive. sansio imports a private name across its own boundary, `from ..templating import _default_template_ctx_processor`, and installs it with `defaultdict(list, {None: [_default_template_ctx_processor]})`. That function reads a Flask global, `ctx = app_ctx._get_current_object()` (templating.py:25). `src/flask/sansio/README.md:5-6` says sansio code "cannot use the Flask globals".
- Distance: another repository. Per the README (lines 3-4), sansio exists "for alternative Flask implementations, for example Quart", and anything Scaffold installs reaches those subclasses.
- Volatility: high for this repo. The function has been rewritten 3 times since Sep 2025 (c2705ffd, 6a649690, c17f3793). One of those is in the 12-month window. On `main`, which is unreleased 3.2 code, 6a649690 changed it from tolerating a missing context (`_cv_app.get(None)`) to requiring one (`_get_current_object()` raises outside a Flask context). `ctx.py`, whose `AppContext` shape it reads, changed 5 times in 12 months. That ties it for second among source files, behind `app.py` (11).
- Change scenario: the planned 4.0 cleanup of contexts (the `RequestContext` alias at ctx.py:528-540, the ctx-signature shim at app.py:251-306) or another change to what templates get by default (c17f3793 did this for `session`). Either one means editing templating.py:21-33. Because scaffold.py:184 installs the processor on every Scaffold, every sansio consumer that doesn't replace it changes behaviour too, and someone has to check that in that consumer's own repository.
- Smallest fix (move, fix #2): change scaffold.py:184 to `defaultdict(list)` and delete the import at :19. Register the processor in `Flask.__init__` straight after `super().__init__(...)` in app.py (`self.template_context_processors[None].append(_default_template_ctx_processor)`) and add the name to the existing `.templating` import at app.py:51.
  - Strength across sansio goes from intrusive to none.
  - The knowledge moves next to `Flask.update_template_context` (app.py:594-627), the only code that runs the processors. About +2/−2 lines.
  - Side effect: WSGI blueprints stop carrying their own copy (sansio/blueprints.py:410 copies it under the blueprint's name today). The processor then runs once per render instead of once per blueprint level plus once for the app. The output is the same, because the processor only sets `g` and `request`.
  - No test, doc or example refers to the function or to `template_context_processors`, checked with grep.
  - The change scenario then touches `templating.py` and `app.py` only.

No other candidate met the bar of "unbalanced and volatile".

## Tolerated: unbalanced but stable
- **`open_resource` and two other methods are copied between Flask and Blueprint.** `get_send_file_max_age`, `send_static_file` and `open_resource` exist in both `app.py:363-443` and `blueprints.py:55-125`, and their docstrings say "Note this is a duplicate". They are duplicated because sansio may not do IO, and the skill rules out a new shared base class. `blueprints.py` had 0 changes in 12 months, so the copies can stay. **They already disagree, though:** `Flask.open_resource` defaults to `encoding=None` (app.py:413), while `Blueprint.open_resource` (blueprints.py:105) and `Flask.open_instance_resource` (app.py:446) default to `"utf-8"`. CHANGES.rst:80-82 says all three default to utf-8. The disagreement dates from the commit that added the parameter (28d5a4d7, 2024-07). This is a one-line fix, not a refactor; see Questions.
- **The "reading the session marks it accessed" rule is bypassed through private members.** `AppContext.session` sets `accessed` (ctx.py:395-403). So `Flask.process_response` calls the private `ctx._get_session()` (app.py:1466-1467), and `test_session_accessed` reads `app_ctx._session` 8 times (tests/test_basic.py:253-277). Everything is in the same package with the same owner. It churned in Feb 2026 (c17f3793, a411a243, 7b008869) and hasn't changed in the 9 months since. Fix #1: a one-line comment at app.py:1466 saying why the private getter is used.
- **`helpers.py` is a partial junk drawer.** Next to the view helpers that `flask/__init__.py` re-exports, it holds:
  - package-path discovery (`get_root_path`, whose only caller is sansio/scaffold.py:96)
  - blueprint-name splitting (`_split_blueprint_path`, helpers.py:645, called from wrappers.py:195 and sansio/app.py:974)
  - env-flag readers
  - teardown error collection (`_CollectErrors`, helpers.py:654, called from ctx.py:486 and app.py:1496 and :1531)

  Its 5 changes in 12 months each touched a different member. The misplaced members are stable except `_CollectErrors`, which was added Feb 2026 and is not released yet (3.2.0.dev). Next time it is touched, move it into ctx.py beside `AppContext.pop`: about 0 net lines, with imports changing in 2 files.
- **The default redirect status 303 is written twice,** at helpers.py:255 and sansio/app.py:940. Both changed together in eca5fd1d, once in 12 months. `flask.redirect` always passes `code` through (helpers.py:276), so the second default only applies to direct `app.redirect()` calls.
- **sansio reads config keys whose defaults only subclasses define.** `default_config` is only annotated in sansio (sansio/app.py:277), yet sansio reads `PROVIDE_AUTOMATIC_OPTIONS` (:642), `TRAP_*` (:911, :914) and `TEMPLATES_AUTO_RELOAD` (:567). The defaults are in app.py:205-235, and any other implementation has to repeat them. The last key added this way was d718ecf6 (2024-06). The key set hasn't changed in 12 months; 329c32b9 only reformatted it.
- **Other paths from sansio to Flask globals:** `App.logger` reaches the `request` global and the WSGI `wsgi.errors` stream (logging.py:9, :25-26). The explain-template path in `DispatchingJinjaLoader` reaches `_cv_app` and an `isinstance` check against the WSGI-only `Blueprint` (debughelpers.py:8-9, :140, :146). The `_AppCtxGlobals` default (sansio/app.py:24, :183) has a repr that reads `_cv_app` (ctx.py:112). All of these fail soft. logging.py and debughelpers.py had 0 changes in 12 months.
- **Flask and sansio `App` repeat the same 95-line class docstring and 10-parameter constructor** (app.py:109-203 and :308-332 against sansio/app.py:61-155 and :280-299). The constructor changed once in 36 months, and that was a typing sweep.

## Questions for you
- **Is `flask.sansio` still a live contract with Quart or anyone else, and who owns that boundary?** I can't see Quart from here.
  - If Quart replaces Scaffold's default processor, the Finding 1 fix costs it nothing.
  - If Quart inherits the processor, its template rendering would raise once it runs against `main`, because of 6a649690 (unreleased). Then the fix matters more and needs a note to Quart.
  - If sansio no longer has external users, Finding 1 drops to "tolerated". The duplicated IO methods, docstrings and config-default protocol above then become the price of a split nobody uses. Merging sansio back is a large decision, and it is yours.
- **Is `encoding=None` on `Flask.open_resource` (app.py:413) intended?**
  - Changing it to `"utf-8"` matches CHANGES.rst and the other two methods. But it changes text-mode reads for existing users on non-UTF-8 locales, mainly Windows.
  - Keeping it means correcting CHANGES.rst and the docs instead.
- **What do you expect to change in the 3.2 → 4.0 cycle?** History points to contexts (ctx.py, app.py, templating.py) as the active area, and the deprecation shim at app.py:251-306 is scheduled for removal in 4.0.
  - If templates and context defaults will keep moving, Finding 1 is worth doing now.
  - If sansio and templating are effectively frozen, it can wait.

## Not checked
- docs/ (87 files): not audited.
- examples/ (3 standalone apps): I only grepped them for imports of Flask internals and found none.
- tests/: the co-change script filters them out. I only grepped them for private-member access (the result is under Tolerated).
- CI (`.github/workflows/*`, `.pre-commit-config.yaml`): these are the top co-change pairs (64–88%), but they come from version-pin bumps in "update dev dependencies" commits made with tooling. They are not design coupling.
- `json/`, `sessions.py`, `config.py`, `views.py`, `wrappers.py`, `cli.py`: mapped through imports and grep, not read in full.
- Quart and Flask extensions: separate repositories. I can't see whether they rely on sansio defaults or on private names such as `flask.globals._cv_app` or `flask.helpers.get_root_path`.
