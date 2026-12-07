# coupling-audit: framework review (r5)

Probes used a copy of the fixture, shallow and blobless clones of it, synthetic repos (`review3/`), and `cochange.py` on Flask. All 48 tests pass.

## Issues, most severe first

1. **The verifier's refutations contradict the verdict rules.** `verifier-brief.md:11` refutes a finding if "a test already fails", but silence only ranks findings (`candidates.md:72`); the verdict doesn't use it (`:62`). `verifier-brief.md:10` refutes when both ends are in "one module", yet a junk drawer is unbalanced *because* its distance is low (`model.md:62`). `:12` refutes the finding when only the fix is wrong. `SKILL.md:99` moves every DROP to Dropped unless new evidence answers the objection, and a true objection can't be answered.
   *Failure:* a high-volatility finding that has a test, or any junk drawer, gets Dropped.
   *Fix:* answers DROP (the evidence fails), DOWNGRADE (name the verdict rule), FIX-ONLY. Give the verifier `model.md`'s balance table.

2. **`check_report.py` passes wrong Findings.** Each case below printed OK.
   - With a heading other than `### N.`, such as `### Finding 1:`, every per-finding check is skipped (`:210`).
   - Any History line containing "user" passes (`:165`), for example `hypothetical: a user-facing change`. `report.md:22` has no user-confirmed form.
   - `user:` and `docs:` volatility is never checked to be high (`:150-156`), so `user: "frozen by law"` passes.
   - When both ends are in one file, the History check is skipped (`:169`).
   - A quote may be any substring (`:100`), such as `` `30` ``, against `candidates.md:37`.
   - A path with `[ ]( )` escapes `CITE` (`:34`) but satisfies Ends (`:125`): `` `app/[id]/page.tsx:2` `fake` `` passed.
   - Measured hashes need only touch an end's *file*: the creation commit plus a sweep passed as "3 days".

   *Failure:* a Question with one measured day or a hypothetical History ships as a checked Finding.
   *Fix:* fail Findings with no `### N.` headings. Require `History: user: "…"`. Fail same-file ends. Require the whole normalised line as the quote. Widen `CITE`. Put `--lines` in Volatility and rerun `volatility.py`.

3. **False positives force rewording.** A dotted identifier in a rung-2 fix (`` `billing.rules.REFUND_WINDOW` ``) fails with "only rung 7 may add something new" (`:182-184`). `` `redis:6379` `` fails with "no such file: redis" (`CITE`). An 8-hex colour or an Alembic revision id inside a quote fails with "no such commit" (`:35`). `SKILL.md:97` forbids rewording.
   *Failure:* the agent escalates a correct rung-2 fix to rung 7, or demotes a correct finding.
   *Fix:* treat a span as a path only if it contains `/` or exists. Skip hash checks inside quotes. Make the message say "path does not exist".

4. **There are two definitions of thin history.** `cochange.py:19`: fewer than 20 *used* days or fewer than 50 commits. `volatility.py:25,66-67`: fewer than 20 *raw* days, with the comment "as in cochange.py". On Flask over 12 months, cochange prints THIN (18 days, 37 commits) and volatility sees 27 days, not thin.
   *Failure:* 0 days rates LOW (Tolerated) where `SKILL.md:61` and `cochange.py:91` say unknown (Question).
   *Fix:* one shared `is_thin()`, plus an equality test (principle 6).

5. **volatility.py loses history.** In a shallow clone (`--depth 30`), the boundary commit, a helpers-only tweak, is labelled "created these lines", and the window shrinks to about 5 months while the report still says "in 12.months". A function extracted to another file turns 3 real change days into `LOW (0 days …)`. Whole-file renames are followed.
   *Failure:* agent-split code, the README's target, is rated frozen and Tolerated.
   *Fix:* refuse shallow clones. When the creating commit deletes lines elsewhere, print `MOVED?` and rate UNKNOWN.

6. **Range mode uses the wrong revision and lets the change vouch for itself.** The checker reads the working tree (`check_report.py:53-61`), `-L` uses HEAD's line numbers, and `SKILL.md:22` forbids switching branches. `candidates.md:68` ("a commit inside the range counts") contradicts `cochange.py:32` ("not evidence for itself").
   *Failure:* `main..feature` can't pass the checker. A dirty tree silently shifts the measured lines. A session's own three days of edits rate HIGH.
   *Fix:* require B == HEAD and a clean tree; exclude in-range commits from volatility.

7. **The partial-clone guard covers step 6 only** (`SKILL.md:24`). In a blobless clone, step 1's `git diff --shortstat A B` (`SKILL.md:42`) fetched a pack (3 → 6 object files). The verifier's "read their diffs" also fetches. Non-interactive runs have no route. The Flask clone is itself blobless.
   *Failure:* a "read-only" audit writes packs into `.git` before the user is asked.
   *Fix:* check at step 1, tell the verifier, and treat measured volatility as unknown when nobody can be asked.

8. **"Measured … at each end" has no rule for combining the two** (`model.md:40`). The template has a single `measured: N days` (`report.md:21`); the checker reads the first Volatility line and unions the days of both ends. `SKILL.md:63` uses `%ad`, while every script uses `%cd`; they differ for 37 of Flask's 214 commits over 36 months.
   *Failure:* 2 days at one end plus 1 at the other becomes HIGH; the verifier and the checker count different days.
   *Fix:* state the rule and paste both `report as` lines; switch to `%cd`.

9. **The file split hides rules from the steps that need them.** Step 2 picks prefixes "so that CROSS means at least medium distance" (`SKILL.md:51`), but `model.md:32` (a folder is not a package) is read only after step 3 (`SKILL.md:65`). The subagents for more than 200 files (`SKILL.md:45`) get no brief, and reference files can't carry `${CLAUDE_SKILL_DIR}`.
   *Failure:* a folder split is called medium distance; subagents can't find `volatility.py`, the user's notes or `--since`.
   *Fix:* read `model.md` at step 2; add a subagent brief with paths, notes, `--since` and the map.

10. **cochange tags manifests and deleted files CROSS.** On Flask, `pyproject.toml <-> src/flask/cli.py` and `app.py <-> tox.ini` are both CROSS, and tox.ini is gone. The cause is `cochange.py:72`.
   *Failure:* noise fills the "top five CROSS pairs" (`SKILL.md:45`).
   *Fix:* tag pairs outside the modules `outside`; add manifests to `NOISE`.

11. **Test gaps.** The gc lint (`test_skill_lint.py:64`) misses `git -c core.quotePath=false log` and `git --no-pager`. `git status --porcelain` (`test_scripts.py:75-78`, `test_skill_lint.py:193`) can't see `.git` writes, the lesson of `principles.md:82`. Also untested: thin-history agreement, the `user:`/`docs:` branches, the "user" escape, bad headings, item 3, and "created these lines" for anything but the root commit.
   *Failure:* items 2–5 regress silently.
   *Fix:* snapshot `.git/objects`; add the cases above.

12. **Smaller drift.**
   - Rung 7 must rule out only rungs 1–4 (`fixes.md:17`).
   - Findings beyond five have no home (`candidates.md:70-75`).
   - `fixes.md:27` is not in `report.md:24`.
   - `A B` and `FILE_A FILE_B` are placeholders (`SKILL.md:42,63`).
   - `README.md:65` says "exactly as written", but the inline commands never run.
   - `principles.md:33` says "no editing tools", but the verifier has Bash.

   *Failure:* an agent skips rungs 5–6, or drops overflow findings silently.
   *Fix:* fix each line.

## Good, keep as is

- `CommandsInSkillMdRun` and runnable example values that warn loudly when copied.
- The quote check's "it is on line N" hint, and the hash-existence check.
- `volatility.py`: counts distinct days, marks sweeps without dropping them, prints a copyable `report as:` line, refuses partial clones.
- Labelled volatility, `unknown` → Question, "never merge on looks alone".
- `OneSourceOfTruth`, the hard caps, "nothing found" as a valid result.
- The verifier gets only the draft and the repository path.
- `cochange.py` counts the whole repository; `--scope` filters only the output; `--rev A` handles ranges.
