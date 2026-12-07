# Coupling audit: src/flask
History: 214 commits: 125 used, on 60 distinct days (2023-12-13 to 2026-10-30); 2 skipped for touching >30 files; 87 touched only tests, docs or ignored files (36.months; 12.months printed THIN HISTORY) · Verified by: fresh subagent

No candidate met the bar for a Finding (high volatility plus a commit that changed both ends). The two strongest are Questions; both sit on the boundary that `src/flask/sansio/README.md` documents ("cannot use the Flask globals").

## Questions for you
- Should sansio drop Flask's processor? `src/flask/sansio/scaffold.py:184` `] = defaultdict(list, {None: [_default_template_ctx_processor]})` runs `src/flask/templating.py:25` `ctx = app_ctx._get_current_object()` (raises outside Flask since 6a649690). measured: 2 days (c17f3793, 6a649690, c2705ffd). Fix: rung 1, register it in Flask's app and Blueprint, like 5fdce4c3.
- Must every sansio subclass supply `PROVIDE_AUTOMATIC_OPTIONS`? `src/flask/sansio/app.py:642` `and self.config["PROVIDE_AUTOMATIC_OPTIONS"]` needs `src/flask/app.py:234` `"PROVIDE_AUTOMATIC_OPTIONS": True,`; d718ecf6 changed both. measured: 1 day (d718ecf6). Fix: rung 1, give `src/flask/sansio/app.py:277` `default_config` these defaults; subclasses extend it.

## Tolerated
- Routing flag smuggled on werkzeug's Rule: `src/flask/sansio/app.py:652` `rule_obj.provide_automatic_options = provide_automatic_options  # type: ignore[attr-defined]` · `src/flask/app.py:1015` `getattr(rule, "provide_automatic_options", False)`. measured: 0 days in 36.months at both ends. A one-sided rename fails `tests/test_basic.py:40`.
- sansio imports IO-layer private names: `src/flask/sansio/app.py:183` `app_ctx_globals_class = _AppCtxGlobals` and `src/flask/sansio/app.py:974` (`_split_blueprint_path`). measured: 0 days in 36.months. A problem once ctx.py or helpers.py change them for Flask-only reasons.
- `src/flask/helpers.py` mixes public helpers with `get_root_path` (sansio/scaffold.py), `_split_blueprint_path` (sansio, wrappers) and `_CollectErrors` (app, ctx). Those measured: 0 days in 36.months (fbb6f0bc created `_CollectErrors`). Costly if sansio needs more: `src/flask/helpers.py:17` `from .globals import _cv_app`.
- `src/flask/blueprints.py:30` `cli_group: str | None = _sentinel,  # type: ignore` depends on identity at `src/flask/sansio/blueprints.py:342` `elif cli_resolved_group is _sentinel:`. measured: 0 days in 36.months (sansio end). A rename fails at import.

## Dropped
- Top CROSS pair ctx.py ↔ helpers.py (5 commits, 4 days): `src/flask/helpers.py:391` `flashes = app_ctx._flashes` reaches a private attribute, but both files are one package, so this is cohesion.
- cli.py ↔ json/provider.py (3 commits, 3 days): the shared commits 52df9eed and 6000e80a are version and typing sweeps; no shared knowledge.
- app.py ↔ sessions.py (5 commits, 5 days): documented `SESSION_COOKIE_*` config keys (e.g. 9efc1ebe); contract strength inside one package.
- `src/flask/app.py:270` `cls.update_template_context,` was added to the `__init_subclass__` list by bfc8f983, after 6a649690 changed that signature; both ends in one class, low distance.

## Not checked
- Quart or other projects built on `src/flask/sansio`: outside this repository, so both Questions' cost there is hypothetical.
- Session cookies already stored by browsers against the tag format in `src/flask/json/tag.py`.
- tests/, docs/ and examples/: outside the scope.
