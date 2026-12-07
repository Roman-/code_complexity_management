# coupling-audit: recheck of the r5 items (r6)

70 tests pass. Probes rerun on a rebuilt fixture, its shallow and blobless clones, the r5 repos and Flask.

## Verdicts

1. **FIXED.** The verifier answers DROP / DOWNGRADE / KEEP, and handles junk drawers and failing tests (`verifier-brief.md:9-15`).
2. **FIXED.** Six of the seven r5 cases now FAIL. `user: "frozen by law"` still passes, by design: the verifier's DOWNGRADE handles it (`README.md:76`). New problem 1 is a regression here.
3. **PARTLY.** The three r5 cases pass now. Dotted hosts still fail: `` `db.internal:5432` `` and `` `127.0.0.1:8000` `` give "path does not exist" (`check_report.py:102-103,128`).
4. **PARTLY.** `is_thin` is shared, but `volatility.py:274` applies it without `--ignore` and at HEAD. With `cochange.py --ignore '^data/'` the repo is THIN (16 used commits), while `volatility.py` on it prints `LOW (0 days …not thin)`.
5. **PARTLY.** Shallow clones are refused (exit 2). MOVED? needs at least 5 lines deleted elsewhere (`volatility.py:289`), so my r5 repro (a 3-line function extracted, history not thin) still rates `LOW`.
6. **PARTLY.** `--range` rejects in-range evidence (tested). "B checked out, clean tree" is only an instruction (`SKILL.md:40`), and nothing checks it. A dirty tree outside range mode isn't mentioned at all, though the checker reads the working tree and `-L` reads HEAD.
7. **FIXED.** The check runs before step 1 (`SKILL.md:25-27`). In a blobless clone the checker, `--pair` and `copies.py` added no objects; only `--allow-fetch` fetched (6 → 24).
8. **FIXED.** "The higher of the two ends", both lines pasted (`model.md:45`); `%ad` is gone.
9. **FIXED.** `model.md` is now read at step 2 (`SKILL.md:52`), and large scopes get a subagent brief (`SKILL.md:48`).
10. **FIXED.** On Flask (36 months), `pyproject.toml` and `tox.ini` no longer appear; `outside` and `(gone)` are tested.
11. **FIXED.** The lint regex now catches `git -c …` and `git --no-pager`, and the tests compare a `.git` snapshot. Still untested: the `user:` and `docs:` volatility branches.
12. **PARTLY.** Most drift is fixed. Still stale: `README.md:38` (every candidate needs a commit), `README.md:50` ("no editing tools"), `principles.md:82` ("clean git status").

**Totals: 7 FIXED, 5 PARTLY, 0 NOT FIXED.**

## New problems, most severe first

1. **A fake History hash passes inside a code span.** `check_hashes` blanks every backtick span that isn't a bare hash or a `git` command (`check_report.py:152-153`). `check_finding` then skips History hashes that don't exist (`:246-247`, `continue`). Reproduction: `` - History: `deadbee1 Change refund window to 14 days` `` printed OK. That brings back the original "hash from the environment" failure.
   *Fix:* FAIL on a missing hash in History and Volatility, whatever the backticks.
2. **The MOVED? remedy can't be carried out.**
   - `model.md:44` and `volatility.py:315-316` say to measure the old location at `<hash>^`, but `volatility.py` lost `--rev` and hard-codes HEAD (`:269`). On the old path it exits 2 (`file pkg_a/rules.py has only 2 lines`).
   - The checker also requires the measured path to be an end and reads only HEAD (`check_report.py:90,178`).

   An agent following the text will count by hand.
   *Fix:* restore `--rev` for this, or say "leave it unknown".
3. **A junk drawer with measured volatility always fails.** For a Module that is a directory (`report.md:165`), the checker fails "volatility measured over src/app/billing/rules.py, which is not one of the ends" (`check_report.py:178-179,215`).
   *Fix:* accept measured paths under the Module prefix.
4. **`is_path` can't cite files without an extension.** `Dockerfile:3` as an end gives "Ends needs two pairs" (`check_report.py:102-103,207`); Makefile and Procfile fail the same way. A port or env name shared between a Dockerfile and the app is a typical high-distance case.
   *Fix:* treat a token as a path if it exists or contains `/`.
5. **The creation commit counts as History.** `--pair` lists it as "changed both" (`test_scripts.py:107`), and the checker accepts any commit touching both files (`check_report.py:250-253`), so a duplicate created in one commit vouches for itself. `SKILL.md:71` also omits `--rev` for range mode.
   *Fix:* reject History equal to either end's oldest `-L` commit.
6. **The subagent brief omits the copies command** (`SKILL.md:48`), yet `candidates.md:78` points subagents to it.
7. **Copied examples fail silently.** `copies.py --scope src/app` on a repo without that path prints "none" with no WARNING, and `HEAD~20 HEAD` (`SKILL.md:45-46`) runs silently too.
