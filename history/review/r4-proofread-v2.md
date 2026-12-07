# Proofread: coupling-audit v2 (full) and v2-lite (short)

Files: `skill-v2/SKILL.md` (full, 227 lines) and `skill-v2-lite/SKILL.md` (lite, 144 lines). Line numbers are from those files. Both frontmatters parse as valid YAML. No `$` followed by a digit appears anywhere in either file, so the substitution bug isn't present. The bash/python block is byte-identical in both files.

Script runs on flask (HEAD 49943b5a, Git 2.34.1):
- Defaults: `57 commits; 37 used, on 21 distinct days (2025-11-05 to 2026-10-30); 0 skipped for touching >30 files`, then `THIN HISTORY`, 15 files, and no pairs (`none`).
- `SCOPE=src/flask SINCE=36.months`: `214 commits; 126 used, on 75 distinct days (2023-10-01 to 2026-10-30); 0 skipped ...`, not thin, and 25 pairs (10 CROSS).
- Neither run raised an error. The misleading output is covered in items 2, 5, 6 and 14.

The flask clone is a `blob:none` partial clone that already had 1,037 packfiles. Items 1–3 depend on that.

---

1. **Copyable git commands break the skill's own read-only rule (both files). Severity: high.**
   - Full L11 says "Run git as `git -c gc.auto=0`, because even a read can trigger a repack". The commands the agent is told to run leave the flag out:
     - full: L42 (`git log ... -L`), L60 (both `git diff`), L116 (`git log --format='%h %ad %s'`), L187 (`git show --stat`), L224 (`git diff --shortstat`);
     - lite: L32, L86, L123 and L142.
   - The refutation brief (full L190, lite L125) doesn't pass the rule on to the subagent either.
   - In a partial clone, `git show`, `git log -L` and `git diff -C -C` fetch missing blobs on demand ("lazy fetch"), and each fetch then runs `git maintenance run --auto` and `git gc --auto`. I checked this in a scratch partial clone: a plain `git show --stat` started `gc --auto` and repacked 3 packs into 1. Flask has more than 1,000 packs, so the first command copied verbatim would repack it.
   - `-c gc.auto=0` stops the repack but not the download. Each lazy fetch still uses the network and writes a new pack.
   - Fix:
     - Write every git command in both files with `git -c gc.auto=0`.
     - Add "run git only as `git -c gc.auto=0`" to both briefs.
     - Add to step 1: "If `git config --get-regexp '^remote\..*\.promisor'` prints anything, this is a partial clone: history commands will download blobs. Tell the user before step 3."

2. **The script's `git log --name-only` downloads data in partial clones and fails silently offline (shared block, full L79 / lite L50). Severity: high.**
   - Rename detection is on by default, and detecting inexact renames needs file contents (blobs).
   - In a scratch `blob:none` clone, the script's `git log` started 2 lazy fetches and wrote a new pack. With `--no-renames` it started 0.
   - With the remote unreachable (a common sandbox), git prints `fatal: unable to read <sha>` to stderr. Python still prints `0 commits; 0 used, on 1 distinct days (- to -)` and `THIN HISTORY`, and the pipeline exits 0.
   - Fix: change the line to `git -c core.quotePath=false -c gc.auto=0 log "$REV" --since="$SINCE" --no-merges --no-renames --name-only --format='@@%cd' --date=short |`. The script only needs file names. (`%cd` also fixes the date mismatch in item 14.)
   - Also put `set -o pipefail` at the top and `|| echo "GIT FAILED: the counts above are incomplete"` after the closing `'`.

3. **The `measured:` command ignores the window, counts the commit that created the lines, and prints whole patches (full L42, lite L32). Severity: high.**
   - Command as written: `git log --format='%h %ad' --date=short -LSTART,END:FILE`. It has no `--since`, so it covers all history while the text says "N distinct days in the window".
   - On flask, `-L100,110:src/flask/sessions.py` returns only two commits:
     - `10c99e95 2011-07-07`, the commit that created the file;
     - `524fd0bc 2020-04-04`, which removed `(object)` from a class line.
   - `-L1,80` returns 52 commits all-time, against 5 within 36 months.
   - Without `-s`, every hit comes with its full diff.
   - Because "3 or more distinct days" makes volatility high, an agent copying this command will turn old history and cosmetic changes into Findings.
   - "The lines holding the knowledge" also doesn't say which end's lines to measure.
   - Fix: `git -c gc.auto=0 log --since="$SINCE" --no-merges -s --format='%h %ad %s' --date=short -L<start>,<end>:<file>`, run at each end. Add: "Don't count the commit that created the lines, or sweeps such as formatting, typing or Python-version drops. Read the subjects."

4. **Measured volatility of 1–2 days fits no verdict, and lite never defines "low" (full L45 and L159–163; lite L35 and L105–109). Severity: high.**
   - In the full file:
     - high means "3 or more distinct days";
     - low means "measured at 0 in a window that isn't thin";
     - a Question needs "unknown";
     - a Finding needs "high";
     - Tolerated needs "low".
   - So an unbalanced candidate whose lines changed on 1 or 2 days, with a real commit, has no verdict. That will be common.
   - Lite only says "Measured on 3 or more distinct days counts as high". It never says when volatility is low, yet Tolerated depends on it.
   - Fix (both files): "Measured 1–2 days, or 0 in a thin window, is `unknown` → Question. Low means the user or the docs say the knowledge is frozen, or it was measured at 0 in a window that isn't thin."

5. **Mapping at "one level below the scope" gives a useless map in src-layout repos, and `CROSS` only means "different folder" (full L36, L67 and L75; lite L27, L41 and L46). Severity: medium.**
   - For a whole-repo audit of flask, "one level below the scope" gives `src docs examples tests`. With `MODULES='src examples docs tests'` and `SINCE=36.months`, the only CROSS pair is `pyproject.toml <-> src/flask/cli.py`, and all of its commits are sweeps (see item 6).
   - With the default `MODULES=''`, every folder boundary prints as `CROSS`. That contradicts "A folder is not a package" (L36).
   - `MODULES` prefixes are matched with a bare `startswith` and are not normalised, unlike `SCOPE`:
     - `api` also matches `api_client/x.py`;
     - `./src/x` matches nothing, so every file silently falls back to its folder.
   - Fix:
     - Step 2 should say: "List modules one level below the top source package (e.g. `src/flask/`), skipping folders that only hold one package."
     - When `MODULES` is empty, tag pairs `DIR` instead of `CROSS`.
     - Normalise the prefixes: `mods = sorted((os.path.normpath(m) for m in env["MODULES"].split()), key=len, reverse=True)` and `next((m for m in mods if f == m or f.startswith(m + "/")), ...)`.

6. **The ">30 files" skip is applied after noise filtering, so sweeps slip into the pairs (shared block, full L92–99). Severity: medium.**
   - `len(f) > 30` counts files that survive the noise filter. `87d5f5b9 "update project files (#5457)"` touched 37 files but counts as about 11, so it is used, and the summary still says `0 skipped for touching >30 files`.
   - In the `SCOPE=src/flask SINCE=36.months` run, the second CROSS pair, `pyproject.toml <-> src/flask/cli.py` (5 commits, 5 days), is made entirely of sweeps:
     - "drop support for Python 3.10"
     - "drop end of life python versions"
     - "fix pyright type errors"
     - "update project files"
     - "address mypy strict findings"
   - Fix: store all names, apply the cap to the raw count, then filter. For example:
     - `elif line and cur is not None: cur.append(line)`
     - `used = [(d, {x for x in f if not noise.search(x)}) for d, f in commits if len(f) <= 30]`, then drop the entries whose set is empty
     - `big = sum(len(f) > 30 for _, f in commits)`
   - Also give build or config manifests as an example in the `IGNORE` comment (e.g. `'(^|/)(pyproject\.toml|tox\.ini|setup\.cfg|package\.json)$'`).

7. **Lite gives a different rule for THIN HISTORY (lite L86 vs full L115). Severity: medium.**
   - Lite: "If the output says THIN HISTORY, `measured:` volatility is unknown."
   - Full: rerun with `SINCE=36.months` first, and only then treat it as unknown.
   - On flask the difference decides the outcome. 12 months is thin (37 used commits), 36 months isn't (126 commits, 75 days). Lite would discard every measured volatility, so nothing could become a Finding through measurement.
   - Lite's own code comment (L48) says to widen, which contradicts its prose.
   - Fix (lite L86): "If it says THIN HISTORY, rerun with `SINCE=36.months`; if it is still thin, `measured:` volatility is unknown."

8. **A junk drawer can be detected and fixed, but never reported (full L52, L133, L153 and L159; lite L93, L97–109 and L118). Severity: medium.**
   - In the full file's balance table, a junk drawer is low strength at low distance, not "Unbalanced". Yet the Finding verdict starts "it is unbalanced", and the report template needs `Ends:` quotes, which a junk drawer doesn't have. So junk drawers can only end up Dropped.
   - Lite is worse:
     - the detector loses "and whose callers come from unrelated modules", which flags any module of independent helpers;
     - Judge has no record format for a junk drawer;
     - yet rung 5 offers a junk-drawer fix.
   - Fix: add a verdict rule to both files ("Junk drawer → Finding when its groups have different callers and a History commit made a reader wade through unrelated groups; otherwise Question") and a report shape with `Module:`, `Groups:` and `History:` instead of `Ends:`. Restore the callers condition in lite.

9. **The verification check is weaker than the claim it checks (full L187, lite L123). Severity: medium.**
   - History needs "a commit in which both ends changed" (L149). The mechanical pass only checks that the hash "touches at least one end".
   - Lite says "`git show --stat` each hash" without saying what to look for.
   - A hash that touched only the provider passes either check.
   - Fix: "Check that `git -c gc.auto=0 show --stat --format= <hash> -- <file-a> <file-b>` lists both files, and that each Volatility hash touches the quoted lines."

10. **Lite's fix rungs disagree with the full version's (lite L113–121). Severity: medium.**
    - Lite drops rung 6, "Merge packages within one deployable that always change together", and renumbers "add something new" as rung 6. In full, rung 6 is the merge and rung 7 is "add new". So the same "Fix (rung 6)" means opposite things in reports from the two versions.
    - Dropping the merge rung also removes the cheapest fix for functional coupling across packages in one deployable.
    - Lite L121 asks for "destinations that already exist", which contradicts its own rung 6, "add something new".
    - Fix: keep the full version's 7 rungs and numbering in lite (one line each), and write "destinations that exist, or 'new' for rung 7".

11. **The lite description depends on the full skill, and the two compete for the same requests (lite L3). Severity: medium.**
    - "Short version of coupling-audit." spends the first words of the description on a skill that may not be installed.
    - If both are installed, both descriptions match "coupling", "module boundaries" and "why one change keeps forcing edits elsewhere", so which one loads is arbitrary.
    - Fix: delete that sentence. Either publish with "install one of the two", or give lite its own triggers ("a quick coupling check; use the full coupling-audit for large repos, architecture reviews or git ranges").

12. **Lite drops rules whose absence produces wrong findings (lite L31, L88–111 and L4). Severity: medium.**
    - `docs:` has become "an ADR or README", so any README mention now counts as a source. Full requires one that "says this knowledge will change, or is frozen".
    - A git range is accepted (`argument-hint`, the `REV` comment), but lite never says to "audit only the coupling the range added or strengthened" (full L60). It also drops the copy-detection diff.
    - Copies without evidence aren't routed to "Must X and Y stay equal?", and "never merge on looks alone" is gone. Combined with rung 2, "Delete a duplicate and call the owner", look-alike rules get merged.
    - "Outside tests" is gone from the shared-literal detector, so test fixtures become candidates.
    - Fix: restore each of these as one clause in lite.

13. **"The first word is the scope" has no fallback (full L9, lite L9). Severity: medium.**
    - Both of these are plausible invocations:
      - `/coupling-audit the billing code changes weekly` makes `the` the scope;
      - `/coupling-audit focus on payments` makes `focus` the scope.
    - Fix: "If the first word is not an existing path, a module you can locate, or a range `git rev-parse` accepts, treat all of `$ARGUMENTS` as notes."

14. **The script prints misleading summary lines on edge cases (shared block, L98–103). Severity: medium.**
    - Date range: `--since` filters on the commit date, but `%ad` prints the author date. The default run reports `(2025-11-05 to 2026-10-30)` for a window that starts on 2025-12-07, because `709f83f6` was authored 2025-11-05 and committed 2026-01-24. Fixed by `%cd` in item 2.
    - `57 commits; 37 used ... 0 skipped`: 20 commits that touched only tests, docs or lock files aren't accounted for. Print them, e.g. `20 noise-only`.
    - An empty window prints `0 commits; 0 used, on 1 distinct days (- to -)`. Add `if not commits: print("NO COMMITS: check REV and SINCE"); sys.exit()`.
    - A mistyped `SCOPE` (`src/flaks`) prints the "most changed files in scope" heading with nothing under it, and no `none`. Print `none: does SCOPE exist?`.
    - `THIN HISTORY: widen SINCE` is still printed when `SINCE` is already 36 months. Make it say "rerun with SINCE=36.months; if already 36, measured volatility is unknown".

15. **References to "the first line" point at the wrong line (full L77, L115 and L199; lite L48). Severity: low.**
    - `THIN HISTORY` is the script's second line of output, but the code comment and full L115 say "if the first line says THIN HISTORY".
    - The report header copies only "the script's first line", so a report built on thin history doesn't say so.
    - Fix: "if the output says THIN HISTORY". Header: `History: <the script's first line, plus THIN HISTORY if printed>`.

16. **For git ranges, Findings are in practice unreachable, and the file doesn't say so (full L60, L76, L149 and L159). Severity: low.**
    - With `REV=A`, History must be an earlier commit in which both ends changed. Coupling the range added has an end that didn't exist before A, so every range candidate becomes a Question unless the user confirms a change.
    - That may be intended, but an agent will look for a pre-range commit that can't exist.
    - Fix: say so in step 1: "For a range, new coupling is normally a Question; it is a Finding only if the provider's knowledge already changed on 3+ days before A and the user confirms the consumer must follow."

17. **Other instructions an agent must guess at. Severity: low.**
    - Full L61, "those with the most imports from other modules": imports into the module (fan-in) or out of it (fan-out)? How many modules? Is "more than about 200 source files" counted in the scope or the whole repo?
    - Full L122, "If the user is present": an agent can't tell. Say "unless running non-interactively or the user asked for an unattended run".
    - Full L118, "Don't count by hand anything the script skipped": does it mean the >30-file commits, the noise files, or both?
    - Full L117 asks for hidden coupling ("a rule, format or order that both files assume"), but L146 requires an identifier or literal "that appears at both ends". An ordering assumption often has none, so such a candidate can only be dropped. Allow quoting the line that encodes the rule at each end.

18. **Overclaiming from counts (full L60, lite L86). Severity: low.**
    - "Many insertions with few deletions ... mean code was piled on" draws a conclusion from a count, which L137 forbids ("never evidence"). New features legitimately insert more than they delete.
    - Lite's version is also ungrammatical: "Many insertions with few deletions means".
    - Fix: "can mean code was piled on rather than moved: a place to look, not evidence".

19. **Step 10 is in the wrong order, and lite drops a safeguard (full L222–226; lite L140–144). Severity: low.**
    - "If no test covers both ends, say so and ask before you change anything" is item 5, after "Apply the fix" (item 2).
    - Lite drops this check altogether.
    - Fix: make it part of item 1 in full, and add it to lite.

20. **Language, terms and rendering. Severity: low.**
    - Full L19 is a garden-path sentence: "a purpose you can state without listing its contents, a public interface, and the potential..." reads as if the interface is what you state the purpose without. Make it "a unit that has three things: a purpose ..., a public interface, and ...".
    - Lite L13, "code split into files that stays entangled": make it "code split into separate files that is still entangled".
    - Terms drift between and within the files:
      - "Questions" (L155, L161, L181) vs the template's "Questions for you";
      - "Already-broken" (L190) vs "Already broken";
      - "No candidate passed the evidence rules" (full) vs "Nothing passed the evidence rules" (lite);
      - the word cap is 900 words in full (L195) and 700 in lite (L129). Pick one.
    - Full L185's "several times more often" is an uncited statistic. Cite it or soften to "much more often".
    - In lite, the fenced block (L44) sits at column 0 inside list item 2, which ends the list in CommonMark. That leaves L86 as a detached paragraph and makes item 3 start a new list. Indent the fence and its contents by 3 spaces.
    - The shared comments "path from step 1" and "prefixes from step 2" point at the wrong lite steps: there, step 1 is Map and step 2 is the script itself. Change them to "from the scope" and "from your module map".
