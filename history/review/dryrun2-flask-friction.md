# Friction log: coupling-audit skill v2, dry run on flask `src/flask`

## Unclear, contradictory or costly instructions
- **CROSS tag vs the distance model.** Step 2 says to list modules one level below the scope. Under `src/flask` those are mostly top-level `.py` files in one Python package. When each of those files is its own MODULES prefix, the script tags pairs of them as "CROSS", but the model rates that distance as low (same package). So almost every "CROSS" line was low distance. I treated only pairs that crossed into `flask.sansio` or `flask.json` as medium. The script could tag by package, or the skill could warn about this.
- **The middle of the volatility scale is undefined.** Measured volatility is high at 3 or more days and low at 0. The skill doesn't say what 1–2 days is. I treated it as "not high" and gave it the Question verdict. For `_sentinel` (1 day, and that day the line moved rather than changed meaning) I used Tolerated anyway. That was a judgement call.
- **What counts as a change to the knowledge.** For `measured:`, `-L` counts every commit that touches the lines: mypy and pyright fixes, formatting, docstrings. The skill also says "how often a file changes is not how often this knowledge changes". I left out tooling-only and docstring commits by hand. The verifier went further: of the 3 days on `_default_template_ctx_processor`, only 6a649690 changed what a sansio user would see. The rule needs to say which counts.
- **Which window to measure.** The skill doesn't say whether `measured:` uses the script's window. I used 36 months, since 12 months was THIN. `--since` filters on committer date, so 5fdce4c3 (authored 2023-10-01, committed 2024-04-07) fell inside the window although its author date looks too old.
- **Already broken vs distance.** The rule says to report "whatever the volatility" but is silent on distance. The `open_resource` mismatch sits within one package, which the balance table calls cohesion. I reported it because it is a defect now. The verifier flagged the same tension and still kept it.
- **Caps vs evidence.** "Each under 30 words" also applies to Already broken entries, which need two quotes plus a source. That fits only barely, and leaves no room for the Fix or Check lines that findings get. I moved the fix decision into Questions.
- **Junk drawer.** Detector 6 has its own record format, but the verdict list assumes an unbalanced pair. Fix rung 5 ("move each group to its callers") conflicts with `helpers.py` being a public import path. I put it under Not checked.
- **Third-party rule vs measured history.** The rule makes intrusive coupling to Werkzeug high volatility. The Flask side was measured at 0 days in 36 months. I followed the rule and made it a Question. The verifier dropped it: `tests/test_basic.py:1129-1140` plus the `tests-dev` tox env against Werkzeug main mean a rename fails CI. The rule never asks whether tests already guard a boundary.
- **No Findings.** Nothing passed both gates: high volatility and a real co-change commit. The `_default_template_ctx_processor` item had high volatility on the provider's lines but no co-change commit. The config-key item had a co-change commit (d718ecf6) but only 1 day of change. The template's `## Findings` heading was therefore left out. The "No candidate passed the evidence rules" line also didn't apply, because one Already broken item did pass.
- **"Read the whole function or class."** For the `Flask` and sansio `App` classes (over 1000 lines each), I read whole functions, not whole classes.
- **Reply vs file.** The skill says to give the report as the reply and write a file only on request. The run asked for a file, so I wrote one.

## Steps skipped or done partly
- **Step 4 (check-in):** skipped, because the run was unattended.
- **Step 7 (fix format with rung, deleted ranges and tests):** not used, because there were no Findings. The Already broken fix is a one-line default change, offered as a question.
- **Step 8 brief:** besides the verbatim brief, the draft and the repository path, I added one line: "Run git as `git -c gc.auto=0`. Don't create, modify or delete anything in the repository." I gave no notes.
- **Werkzeug evidence:** this came from a werkzeug 3.1.9 copy in another scratch venv, outside the repository. The verifier could not easily check it, and that item was dropped anyway.
- **Not audited in depth:** `cli.py` against Click, `json/tag.py`, and `testing.py` against Werkzeug.

## Did the verification subagent change anything? Yes
- **Q4** (Werkzeug `_load_form_data`): dropped. Tests and the `tests-dev` env catch a rename, so "silently" was wrong. I checked its evidence before dropping.
- **T3** (`_split_blueprint_path`): dropped. It is a pure function used through its signature.
- **Q2:** corrected. 6a649690 is the change that made the processor raise without a Flask context; before it, the processor returned `{}`.
- **Q3:** reframed from one config key to the whole set of keys that sansio reads with no default of its own. The verifier said 8. DEBUG gets a default in sansio's `make_config` (`sansio/app.py:493`), so I wrote 7.
- **T1:** history corrected. 5fdce4c3 created the Flask end; my "unchanged since 2021" applied only to the sansio end.
- **T2:** corrected to say that c77a5203 added a new read.
- **Header counts:** the verifier couldn't reproduce the header's numbers. It counted only commits that touch `src/flask`, but the script counts the whole repository. I kept the script's line, as the template asks.

## Cost
- About 40 tool calls for me and 38 for the subagent (about 97k tokens, about 6 minutes).
- I opened and read the contents (whole or in ranges) of 16 repository files: `src/flask/{app,blueprints,templating,wrappers,debughelpers,logging,helpers}.py`, `src/flask/sansio/{app,scaffold,blueprints}.py`, `src/flask/sansio/README.md`, `pyproject.toml`, `CHANGES.rst`, `docs/design.rst` (grep only), `tests/test_basic.py` and `tests/test_cli.py` (ranges, during verification). I also opened one outside file, `werkzeug/wrappers/request.py`, and the skill itself. grep covered all 24 source files.
- `git log -L` with regex ranges was fast. I didn't use `-S` or `-G`.
- `git status --porcelain` was empty at the end: the repository is unchanged.
