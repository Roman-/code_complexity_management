# Coupling audit: src/flask
History: 214 commits; 126 used, on 75 distinct days (2023-10-01 to 2026-10-30); 0 skipped for touching >30 files (36 months; 12 months was THIN) · Verified by: fresh subagent

## Already broken
1. `open_resource` default encoding: `src/flask/app.py:413` `encoding: str | None = None` vs `src/flask/blueprints.py:105` `encoding: str | None = "utf-8"`. `CHANGES.rst:82` promises utf-8 (28d5a4d7).

## Questions for you
- Should `src/flask/app.py:413` become `"utf-8"`, like `src/flask/app.py:446` and `CHANGES.rst:82`? That changes text-mode reads on non-UTF-8 locales. No test checks the default.
- `src/flask/sansio/README.md:5` forbids Flask globals, yet `src/flask/sansio/scaffold.py:184` installs `_default_template_ctx_processor`. Since 6a649690 it raises without a Flask context (`src/flask/templating.py:25`). Intended?
- Will sansio read more config keys? It reads seven, e.g. `src/flask/sansio/app.py:642`, whose only defaults are `src/flask/app.py:205-235` (d718ecf6). Each new key binds every `App` subclass.

## Tolerated
- `_sentinel` for `cli_group`: default at `src/flask/blueprints.py:30` (5fdce4c3), compared at `src/flask/sansio/blueprints.py:342`. Both use one object; `tests/test_cli.py:682-683` catch drift.
- `_got_first_request`: written at `src/flask/app.py:1045`, read at `src/flask/sansio/app.py:412`. Its meaning is unchanged in 36 months; c77a5203 only added a read.

## Dropped
- Werkzeug `_load_form_data` override (`src/flask/wrappers.py:197`): `tests/test_basic.py:1129-1140` assert the debug error, and `tests-dev` runs against Werkzeug main.
- `_split_blueprint_path`, `_AppCtxGlobals`: sansio uses only their signatures. Both are pure and use no Flask globals.
- `should_ignore_error` and `"werkzeug.debug.preserve_context"`: a declared hook and a documented Werkzeug environ key, both contracts.
- CROSS pairs: top-level files share one package (low distance); sansio pairs are mostly typing or Python-version commits (6000e80a, 9e831e91, 52df9eed).

## Not checked
- `src/flask/cli.py` against Click internals; `src/flask/json/tag.py`; `src/flask/testing.py` against Werkzeug's test client.
- Alternative sansio implementations (Quart) outside this repository.
- `src/flask/helpers.py` as a junk drawer: it is a public import path, so splitting it was not weighed.
