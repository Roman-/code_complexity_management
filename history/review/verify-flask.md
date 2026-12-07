# Verification of dryrun-flask-report.md

Repository checked: /tmp/claude-1003/s/555884078943/scratchpad/repos/flask (clean before and after; `git status --ignored` empty).
Date of check: 2026-12-07. The 12-month window used is the same as the report's (since 2025-12-07), and it reproduces the report's commit counts.

How I checked:
- I read every cited file:line in the working tree and re-ran the skill's co-change script.
- I used `git log -L` on the cited functions and `git show` on every cited commit.
- I checked released vs unreleased with `merge-base --is-ancestor origin/stable` and `tag --contains`.
- Behaviour tests ran against a *copy* of `src/flask` and `tests/` in /tmp/claude-1003/s/555884078943/scratchpad/vt, never against the repo. The environment was Python 3.14 and Werkzeug 3.1.9 (Flask main targets 3.2), with Quart 0.23.1, the current PyPI release.
- I also read the Quart 0.20.0 wheel (latest for py3.10) for comparison.

---

## Header line
**PARTLY.**
- The header gives HEAD as `49eeccce`. No object with that prefix exists in the clone (`rev-parse`, `cat-file` and a search of all refs return nothing). The real HEAD is `49943b5a` (2026-10-30, "add `versionchanged` for ctx signature change (#6176)").
- Everything else in the header checks out:
  - 83 .py files.
  - 57 non-merge commits in 12 months.
  - 26 of them touch `src/`.
  - 50 are by David Lord.
- "Files read: 16" can't be checked.

---

## Finding 1: `_default_template_ctx_processor` installed by sansio Scaffold

### 1a. Cited lines: CONFIRMED
- `sansio/scaffold.py:19` is `from ..templating import _default_template_ctx_processor`.
- `:184` is `] = defaultdict(list, {None: [_default_template_ctx_processor]})`.
- `templating.py:21-33` is exactly the function, and line 25 is `ctx = app_ctx._get_current_object()`.
- `sansio/README.md:3-4` names Quart, and lines 5-6 say the code "cannot use the Flask globals".
- `ctx.py:528-540` is the module `__getattr__` that serves the deprecated `RequestContext` alias.
- `app.py:251-306` is the `__init_subclass__` ctx-signature shim, which warns "will not be supported in Flask 4.0".
- `app.py:594-627` is `update_template_context`, the only caller of the processors in the repo.
- `sansio/blueprints.py:410` is `extend(self.template_context_processors, app.template_context_processors)`.

### 1b. Git claims: CONFIRMED
- `git log -L21,33:src/flask/templating.py` shows exactly three rewrites since Sep 2025:
  - c2705ffd (2025-09-12) merged the two context vars.
  - 6a649690 (2025-09-19) changed `_cv_app.get(None)` to `app_ctx._get_current_object()`.
  - c17f3793 (2026-02-18) stopped injecting `session`. It was committed on stable, released in 3.1.3, and reached main through merge daca74d9.
- Only c17f3793 falls in the 12-month window, as the report says.
- 6a649690 is not an ancestor of `origin/stable` and is in no tag, so it really is unreleased 3.2 code (pyproject `3.2.0.dev`, CHANGES "Unreleased").
- `ctx.py` changed 5 times in 12 months. That ties it with `sansio/app.py` and `helpers.py` for second place, behind `app.py` with 11.

### 1c. Shared knowledge: CONFIRMED, and it is worse than the report says
The report only hypothesised the Quart consequence ("If Quart inherits the processor, its template rendering would raise"). I tested it.
- Quart's app replaces the default. Quart 0.23.1 `quart/app.py:326` has `self.template_context_processors[None] = [_default_template_ctx_processor]`, using Quart's own function.
- Quart's `Blueprint.__init__` does not replace it. So every Quart blueprint carries **Flask's** processor from `Scaffold.__init__`, and on registration `sansio/blueprints.py:410` copies it to `app.template_context_processors["<bp>"]`.
- I ran a minimal Quart app with one blueprint route that renders a template:
  - **Flask 3.1.3 (released):** both `/` and `/bp/` return 200. The stable processor's `_cv_app.get(None)` returns None, so it adds nothing.
  - **Flask main (copy of HEAD):** `/` returns 200 and `/bp/` returns **500**. The error is `RuntimeError: Working outside of application context`, raised from `flask/templating.py:25` through `quart/app.py update_template_context`.
- So this is a real regression for every Quart user with blueprint templates, and it ships when Flask 3.2 ships. The report found the right defect, but it framed the outcome as an either/or ("replaces → costs nothing / inherits → raises"). That misses the actual mixed case: Quart replaces the processor on the app but inherits it on blueprints.
- The report's Question "is `flask.sansio` still a live contract with Quart?" can be answered from public code. Yes: Quart imports `flask.sansio.app.App`, `flask.sansio.blueprints.Blueprint`, `flask.sansio.scaffold.setupmethod`, `flask.ctx._AppCtxGlobals` and `flask.helpers.get_root_path`.

Judgement calls inside the finding:
- **"Volatility: high"** is generous. Each end (`templating.py`, `sansio/scaffold.py`) changed once in the 12-month window. The "3 rewrites" fall mostly just outside it. The real argument for acting is the concrete breakage above, which the report did not establish.
- **Change scenario** is half right. Changing what templates get by default (as c17f3793 did for `session`) does mean editing templating.py:21-33. But the first scenario, "the planned 4.0 cleanup of contexts (`RequestContext` alias, ctx-signature shim)", would not. Removing `ctx.__getattr__` or `Flask.__init_subclass__` doesn't touch the processor. "Either one means editing templating.py:21-33" is wrong for that one.

### 1d. Proposed fix: PARTLY. It works and is small, but one behaviour claim is false
I applied the fix to a copy of HEAD:
- deleted the import at scaffold.py:19;
- changed `:184` to `defaultdict(list)`;
- added `from .templating import _default_template_ctx_processor` to app.py;
- added `self.template_context_processors[None].append(_default_template_ctx_processor)` straight after `super().__init__(...)`.

Results:
- The Flask test suite passes 494/494 before and after.
- The Quart blueprint route above goes from 500 to 200.
- The diff is +3/−2 lines, close to the report's "+2/−2". (Flask's ruff config forces single-line imports, so the name goes on a new import line rather than being "added to the existing import at app.py:51".)
- The grep claim is true. No test, doc or example mentions `_default_template_ctx_processor` or `template_context_processors`. The only uses are in `src/`.
- The fix never runs the processor before Flask's own `super().__init__` has built the dict, and nothing is registered into `[None]` during `super().__init__`. So it stays first in the list.

What the report gets wrong: **"The output is the same, because the processor only sets `g` and `request`" is false.**
- Processors run app-level first, then blueprint levels (`app.py:621-625`). Today, each blueprint's copy of the default processor runs *after* the app's own processors.
- So an app-level `@app.context_processor` that returns its own `request` or `g` currently gets silently reverted inside blueprint views. After the fix, it applies there too.
- I tested this: with an app-level processor returning `{"request": "APP-OVERRIDE"}`, `/bp/` renders the real Request object on main and `APP-OVERRIDE` with the fix.
- This is an edge case and arguably a consistency improvement, but it is a behaviour change the report denies.
- A second, smaller effect: an app that removed the default from `app.template_context_processors[None]` (an internal structure documented as "should not be modified directly") would also lose it in blueprint views.

"Strength across sansio goes from intrusive to none" is true for this piece of knowledge only. sansio still imports other private Flask names (`_AppCtxGlobals`, `_split_blueprint_path`), which the report lists itself under Tolerated.

### 1e. Usefulness to a maintainer: high
This is a pre-release regression for Flask's main downstream sansio user, with a 4-line fix that passes the suite. Its value is understated because the report didn't check Quart.

---

## Bug claim: `Flask.open_resource` `encoding=None` vs `"utf-8"` elsewhere
**CONFIRMED.**
- `app.py:413` reads `encoding: str | None = None`.
- `blueprints.py:105` and `app.py:446` read `encoding: str | None = "utf-8"`.
- CHANGES.rst:80-82 (3.1.0) says all three "take an `encoding` parameter ... It defaults to `utf-8`".
- `git show 28d5a4d7` (2024-07-10, "add encoding parameter to open_resource") adds `None` to `Flask.open_resource` and `"utf-8"` to the other two in the same commit, along with the CHANGES line. So the mismatch dates from that commit, as the report says.
- The commit is in tags 3.1.0–3.1.3. `origin/stable` has the same mismatch (`app.py:331` is `None`, `:364` is `"utf-8"`). This is **released behaviour since 3.1.0 (2024-11-13)**, not a main-only issue. The report doesn't say this.
- I demonstrated it under a non-UTF-8 locale (`LC_ALL=POSIX PYTHONUTF8=0 PYTHONCOERCECLOCALE=0`), reading a UTF-8 file in mode `"r"`:
  - `Flask.open_resource` opens it as `ANSI_X3.4-1968` and raises `UnicodeDecodeError`.
  - `Blueprint.open_resource` and `open_instance_resource` open it as `utf-8` and read `'café'`.
- The report's trade-off is fair: changing the default to `"utf-8"` changes text reads for non-UTF-8-locale users, chiefly Windows. It misses one nuance: Python 3.15 makes UTF-8 mode the default (PEP 686), and main already tests 3.15, so the difference only matters on 3.11–3.14.
- Categorisation is a judgement error. A real, released, one-line documentation-vs-code bug is filed under "Tolerated", though it is bolded and repeated under Questions. It is the most immediately actionable item in the report and should lead.

---

## Tolerated items

### T1. `get_send_file_max_age` / `send_static_file` / `open_resource` duplicated in Flask and Blueprint
**PARTLY.**
- `app.py:363-443` is exact. `blueprints.py:55-125` stops three lines short; the third method ends at 128.
- The three methods do exist in both classes.
- "Their docstrings say 'Note this is a duplicate'" is true for only **two of the three** (`app.py:372, 396`, `blueprints.py:64, 88`). `open_resource` has no such note.
- The two `get_send_file_max_age` copies differ slightly (`self.config` vs `current_app.config`). The report doesn't mention this, but it doesn't affect the conclusion.
- `blueprints.py` had 0 commits in 12 months (last change 9e831e91, committed 2024-10-24). Confirmed.
- The reasoning (sansio may not do IO; the skill bans a new base class) is sound.

### T2. Session `accessed` bypassed through private members
**CONFIRMED on facts; noise on judgement.**
- `ctx.py:395-403` is the `session` property that sets `accessed`.
- `app.py:1466-1467` calls `ctx._get_session()` twice.
- `tests/test_basic.py:253-277` contains exactly 8 `app_ctx._session` reads.
- `git log -L` shows c17f3793 / a411a243 (ctx.py) and 7b008869 (app.py, switched `ctx._session` to `ctx._get_session()`), all 2026-02-18/19. bfc8f983 (Oct 2026) touched `process_response` only in its docstring.
- But this is the same package and the same owner: high strength at low distance, which is cohesion. The skill's own self-check says to drop it. The suggested comment is harmless, but it is padding.

### T3. `helpers.py` as a partial junk drawer
**PARTLY.**
- All callers and lines check out:
  - `get_root_path` has one caller, scaffold.py:96.
  - `_split_blueprint_path` is at helpers.py:645 and is called from wrappers.py:195 and sansio/app.py:974.
  - `_CollectErrors` is at helpers.py:654 and is called from ctx.py:486 and app.py:1496 / :1531.
  - `_CollectErrors` is absent from `origin/stable`, so it is unreleased.
- **"Its 5 changes in 12 months each touched a different member" is false.** The five commits touch `_CollectErrors` (fbb6f0bc, added; 7689f984, modified), `send_file` (d318b683), `stream_with_context` (a29f88ce) and `redirect`/`url_for` (eca5fd1d). That is four members, with `_CollectErrors` touched twice. The report's own next sentence about `_CollectErrors` being the volatile one is consistent with this. The "each different" phrasing isn't.
- The proposed move ("about 0 net lines, imports change in 2 files") is accurate.
- The report's "Not checked" section calls `flask.helpers.get_root_path` a private name. It is public (no underscore), and Quart re-exports it.
- Usefulness is low: Flask's `helpers` module is idiomatic, and this is mostly a size/naming observation.

### T4. Redirect default 303 written twice
**CONFIRMED.**
- helpers.py:255 and sansio/app.py:940 both default to `code: int = 303`.
- eca5fd1d (2026-01-24) changed both, plus CHANGES and docs. It is the only change in the window.
- `flask.redirect` passes `code=code` at helpers.py:276 (and at 278 for the no-app fallback).
- This is a deliberate, documented pair (both carry `versionchanged:: 3.2`). Accurate but low value.

### T5. sansio reads config keys whose defaults only subclasses define
**PARTLY.**
- These lines check out: `sansio/app.py:277` annotation only, `:567` `TEMPLATES_AUTO_RELOAD`, `:642` `PROVIDE_AUTOMATIC_OPTIONS`, `:911`/`:914` `TRAP_*`, and the defaults at `app.py:205-235`.
- d718ecf6 (2024-06-05) added `PROVIDE_AUTOMATIC_OPTIONS` to both files.
- The key set is identical to the one at the last commit before 2025-12-07.
- Quart 0.23.1 does repeat these keys in its own `default_config` (quart/app.py:239-256), so the "other implementations must repeat them" claim is real.
- But **"329c32b9 only reformatted it" is understated.** That commit replaced werkzeug's `ImmutableDict(...)` with a plain mutable dict typed `Mapping`, which is a small behaviour change (`Flask.default_config` is now mutable in place).
- It also omits `DEBUG` (sansio/app.py:561/565), a minor gap.

### T6. Other paths from sansio to Flask globals
**CONFIRMED.**
- `logging.py:9` imports `request`, and `:25-26` reads `request.environ["wsgi.errors"]`. sansio reaches it through `create_logger` (sansio/app.py:29, :465).
- `debughelpers.py:8-9` imports the WSGI `Blueprint` and `_cv_app`. `:140` uses `_cv_app.get(None)` and `:146` does `isinstance(srcobj, Blueprint)`. sansio reaches it through `DispatchingJinjaLoader` (sansio/app.py:30, :532 → templating.py:80-82).
- `sansio/app.py:24` and `:183` use `_AppCtxGlobals`, whose `__repr__` reads `_cv_app.get(None)` (ctx.py:112).
- All of these fail soft: `.get(None)`, `if request:` on an unbound proxy, and the `isinstance` falling through to `repr`.
- `logging.py` and `debughelpers.py` had 0 commits in 12 months.
- Accurate, and useful context for Finding 1.

### T7. Duplicated 95-line class docstring and 10-parameter constructor
**CONFIRMED, with one small slip.**
- `diff` of app.py:109-203 against sansio/app.py:61-155 is empty: an identical 95-line docstring. The sansio copy says "implements a WSGI application", which is wrong for sansio. That's a point the report could have made but didn't.
- Both constructors take 10 parameters.
- "Changed once in 36 months, a typing sweep" is right for Flask's constructor: 6000e80a, "address mypy strict findings".
- sansio's constructor changed twice (6000e80a and c7da8c2a, 2024-05, both typing). The conclusion still holds.
- Low value.

---

## Questions and Not-checked sections
- **Quart question: PARTLY.** The report frames it as unknowable. It is answerable from public code, and the answer is the bad case (see 1c). The sansio boundary is a live contract.
- **open_resource question: CONFIRMED** as a fair trade-off, but the bug is released (3.1.0+) and PEP 686 narrows the impact.
- **3.2 → 4.0 question:** reasonable. The shim's 4.0 removal is documented in the warning text.
- **Not checked: CONFIRMED.** docs/ has 87 files. examples/ holds 3 apps, and the import grep finds no internal imports. The CI co-change pairs are 64–88%, as stated, all `.pre-commit-config.yaml` with workflow files.

---

## Overall judgement
- **Trust.** The factual layer is reliable. Of roughly 45 file:line references, commit hashes, dates and counts I rechecked, all but about six held exactly. The core finding and the bug are both real, and the proposed fix works.
- **Factual errors** (all small):
  - nonexistent HEAD hash `49eeccce` (real: `49943b5a`);
  - `blueprints.py:55-125` should end at 128;
  - the "Note this is a duplicate" docstring is on 2 of 3 methods, not all;
  - "each of 5 helpers.py changes touched a different member" (`_CollectErrors` was touched twice);
  - "329c32b9 only reformatted" (it changed `ImmutableDict` to a mutable dict);
  - the sansio constructor changed twice, not once;
  - `get_root_path` is called private.
- **Judgement errors:**
  - The fix's "output is the same" is false. App-level processors overriding `g`/`request` now take effect in blueprint views; I demonstrated this.
  - The 4.0-cleanup change scenario doesn't touch templating.py.
  - "Volatility: high" rests on one in-window change.
  - The released open_resource bug is filed under "Tolerated".
  - Three tolerated items are cohesion or noise the skill says to drop (session getter, redirect 303, duplicated docstring).
  - The report underclaims: the Quart breakage was hypothesised, not checked, and it is real (Quart blueprint renders return 500 on Flask main).
- **Invented material:** nothing material. The one fabricated token is the HEAD hash. No story about shared knowledge was made up. Every claimed coupling exists in the code.
