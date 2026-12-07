# Friction log: coupling-audit skill v1, dry run on flask

**Effort.** About 45 tool calls. I opened 16 repository files, whole or in part: app.py, sansio/app.py, sansio/scaffold.py, sansio/README.md, templating.py, ctx.py, testing.py, helpers.py, logging.py, debughelpers.py, blueprints.py, cli.py, `__init__.py`, pyproject.toml, tests/test_basic.py and CHANGES.rst. About 6 more files were only grepped. I also ran about 15 `git show` diffs of old versions. The report says "Files read: 16". The skill doesn't say whether grep hits or historical diffs count; I left both out.

## Unclear or contradictory

- **Step 3 commit floor.** There were 57 commits in 12 months, just over the ~50 floor. But only 26 touched `src/`, and the rest were CI and dependency pin bumps. The floor counts all commits, so on paper the history is "enough" when it really isn't. I decided to use it and label the volatility evidence as weak in the report header. I also ran an extra 36-month window on `src/`, which the skill doesn't mention. That widens the history window, not the audit scope; I'm noting it in case it counts as a deviation.
- **The co-change script hides same-directory pairs.** `app.py`, `ctx.py`, `helpers.py`, `templating.py` and `sessions.py` all live in `src/flask/`. So the script showed none of the source co-changes that mattered, for example c17f3793 touching four of them for one requirement. Its "different directories" output was all CI files. I had to read commit file lists by hand. In a flat Python package, the skill's best evidence source is close to blind.
- **The distance scale is ambiguous for Python.** The scale distinguishes "same module or package" from "another module in the same deployable". In Python a module is a file, and all of `src/flask` is one package and one deployable. Whether `app.py` ↔ `ctx.py` counts as low or medium distance decided whether things like the private `_get_session()` access were cohesion or findings. I treated "same package" as low distance. I treated only the `sansio` boundary as far, because its README declares outside consumers (Quart).
- **Volatility has only three levels: high, low or unknown.** Finding 1's evidence was in between: the function was rewritten 3 times in 15 months but only once inside the 12-month window. I called it "high for this repo" and listed the sources. That is a stretch the scale forced on me.
- **"Only unbalanced and volatile becomes a finding."** This pushed a real defect into "Tolerated". The duplicated `open_resource` methods are stable, but the copies already disagree: `encoding=None` against `"utf-8"`, while CHANGES.rst promises utf-8. The skill has no slot for "stable duplicate that has already drifted". I put it in "Tolerated" in bold and added a question about it. A reader skimming only "Findings" will miss it.
- **The step-2 module map has no place in the step-8 report template.** I built the map in my working notes and left it out of the report.
- **"Scope in the first line" sits awkwardly with the template**, which has both a `# Coupling audit: <scope>` heading and a `Scope:` line. I filled in both.
- **The fix in Finding 1 changes behaviour slightly**, even though the output is identical: the default processor would run fewer times per render. Step 9 says "Behaviour must not change". The report states this effect; whether it counts as a change is unclear.

## Impossible or partly done

- **The other end of the sansio boundary is in another repository (Quart).** The skill says to open both ends and not to guess, and I couldn't open Quart. I relied on the README's own statement for the distance and moved "does Quart replace the default processor?" to Questions.
- **One history query is unfinished.** A `git log -S'_flashes'` pickaxe on the blob-less clone ran more than 3 minutes and I stopped it. So I never got the history of the `app_ctx._flashes` private access (helpers.py:391), and that access isn't in the report. Two other `git log -L` and `-S` runs also took 3 minutes or more and were backgrounded.
- **Out-of-scope observation omitted.** I left out dead code I found: app.py:63-77 has unused TypeVars and an unused copy of `_make_timedelta`, a leftover of the split into `sansio/`. It isn't coupling and the skill has no slot for it.

## Rule slip

- **The first `git log -L` triggered git's automatic garbage collection** ("Auto packing the repository in background"). That modifies `.git` inside the repository, which the read-only rule meant to avoid. It didn't touch the working tree or refs, and `git status` stayed clean. After that I ran every git command with `-c gc.auto=0`. On-demand blob fetches also wrote objects into `.git`, which the instructions allowed.

## Judgement calls

- **Step 1 threshold.** The repo has 83 .py files, so the skill says to audit the whole repository. In practice I audited `src/flask` deeply and docs, examples, CI and tests shallowly. That is closer to the ">200 files" mode, but it is where coupling can live. The report lists the shallow areas under "Not checked".
- **Tolerated list trimmed.** The list ran to 7 one-liners. I cut 2 more that I had found: the `FLASK_RUN_FROM_CLI` handshake and the QUERY method lists, which encode different decisions. I cut them to avoid padding. Even so, the "Tolerated" section is longer than the findings, which may read as padding.
