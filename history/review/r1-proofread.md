# Review of coupling-audit SKILL.md (v1)

Line numbers refer to `skill-v1/SKILL.md` (203 lines). I ran the step 3 block read-only against `repos/flask` (HEAD 49eeccce, 2026-10-30); `git status` stayed clean.

## Findings, most important first

### 1. The step 3 call line is shell redirection, not a placeholder (high)
Line 105: `cochange <scope> 12.months`

- **Problem:** Bash reads `<scope>` as "stdin from a file called `scope`, stdout to a file called `12.months`".
  - Copied literally, it fails with `scope: No such file or directory`. I reproduced that.
  - An agent that swaps only the word inside the brackets (`cochange <src/flask> 12.months`) gets something worse. Opening a directory for reading succeeds on Linux, so the function runs with no arguments, covers the whole repo, and writes its output to a new file `12.months` in the repo root. The agent sees nothing, and an audit that is supposed to be read-only has written a file. I reproduced this in a scratch directory.
- **Fix:** Don't use angle-bracket placeholders inside runnable blocks. Replace the function and the call with variables at the top (see the script in #2). The minimal fix is `cochange . 12.months   # replace . with the scope path`.

### 2. The co-change script's output is mostly noise, and it hides the pairs that matter (high)
Lines 80–102, plus the prose at 108–114. Results on flask over 12 months:

- **Every pair it printed was CI configuration.** All six were of the form `.github/workflows/*.yaml <-> .pre-commit-config.yaml`, or `tests.yaml <-> pyproject.toml`. It printed no source pairs. The noise filter doesn't cover `.github/`, pre-commit config or other tooling files. The instruction "Ignore generated files and data files" (line 108) doesn't tell the agent to ignore these either.
- **The "different directories" test is wrong in both directions.**
  - `a.rsplit("/", 1)[0]` returns the whole filename for a root-level file. So `pyproject.toml` and `.pre-commit-config.yaml` count as being in different directories; this pair appears in the 48-month run.
  - Files in a flat package share one directory, so their pairs are hidden. In flask, `src/flask/app.py <-> ctx.py` and `app.py <-> sessions.py` are dropped, and most of flask's modules live in that one directory.
  - The prose (line 112) talks about "modules", but the script tests "directories". Those are different things.
- **The "used" count is inflated.** It reported `57 commits, 57 used`, but 13 of those commits had no files left after filtering, so only 44 are usable. The corrected script, which also filters CI configuration, counts 37. The 50-commit rule at line 114 therefore passes when it should fail.
- **The noise regex has errors.**
  - `test_[^/]*$` is unanchored, so it filters `latest_version.py`, `contest_rules.go` and `attest_signer.rs`.
  - It keeps `foo.spec.ts`, `pnpm-lock.yaml`, `go.sum`, `__snapshots__/` and `Tests/` (it is case-sensitive).
  - `\.txt$` drops `CMakeLists.txt` and `requirements.txt`, which are build manifests.
- **Scoped runs mislead.** With `--full-diff` and a subdirectory scope:
  - The "most changed" counts for files outside the scope only include commits that also touched the scope. On flask, `src/flask/app.py` shows 8, against 47 over 48 months for the repo, yet line 113 calls churn "your volatility evidence".
  - Pairs where neither file is in scope (for example CI pairs) still print.
- **Fix:** Replace the block with this version. I tested it on flask: it gives clean output for the whole repo and for `src/flask/sansio`, and it handles the `REV` case. It also fixes #1 and part of #5.

```bash
SCOPE=.          # the path from step 1 ("." for the whole repo)
SINCE=12.months  # widen to 24.months or 36.months if fewer than 50 commits are used
REV=HEAD         # for a git range A..B, use A, so the change under audit is not its own evidence
git -c core.quotePath=false log "$REV" --since="$SINCE" --no-merges --full-diff --name-only --format='@@%h' -- "$SCOPE" |
python3 -c '
import sys, re, os, collections, itertools
scope = os.path.normpath(sys.argv[1]); scope = "" if scope == "." else scope
noise = re.compile(r"(^|/)(tests?|spec|__tests__|__snapshots__|fixtures)/|(^|/)test_[^/]*$|_test\.|\.(test|spec)\.|(^|/)\.github/|(^|/)\.pre-commit-config\.ya?ml$|\.lock$|-lock\.(json|ya?ml)$|(^|/)go\.sum$|\.(md|rst|txt|svg|png|jpg|gif|csv|snap)$", re.I)
commits, cur = [], None
for line in sys.stdin:
    line = line.strip()
    if line.startswith("@@"): cur = []; commits.append(cur)
    elif line and cur is not None and not noise.search(line): cur.append(line)
used = [set(f) for f in commits if 0 < len(f) <= 30]
churn, pairs = collections.Counter(), collections.Counter()
for files in used:
    churn.update(files)
    pairs.update(itertools.combinations(sorted(files), 2))
inside = lambda f: not scope or f == scope or f.startswith(scope + "/")
print(f"{len(commits)} commits in window; {len(used)} used (skipped: no source files, or more than 30)")
print("\n== most changed files (outside the scope: counts only commits that also touched the scope)")
for f, n in churn.most_common(15): print(f"{n:4} {f}")
print("\n== pairs changed together >=3 times (same-dir = same directory)")
shown = 0
for (a, b), n in pairs.most_common():
    if n < 3 or shown >= 25: break
    if inside(a) or inside(b):
        same = "same-dir " if a.rpartition("/")[0] == b.rpartition("/")[0] else "         "
        print(f"{n:4} {n/min(churn[a], churn[b]):4.0%} {same} {a}  <->  {b}"); shown += 1
if not shown: print("   none")
' "$SCOPE"
```

The corrected script prints every frequent pair and marks the ones in the same directory. Classifying a pair is then the agent's job, using the module map from step 2. Change line 112 to match: "Map each pair to the modules from step 2. A pair inside one module is expected; a pair across modules is the evidence. Release, version-bump and formatting commits also produce pairs, so read the commit messages (`git log --format=%s -- a b`) before relying on one."

### 3. The balance table needs yes/no inputs, but the skill gives scales with no cut points (high)
Lines 29–49 and 135–139.

- **Problem:** The verdict is read off a two-by-two table (low/high strength by low/high distance). But strength has four levels and distance has six rungs, and the skill never says where "low" ends.
  - Is model coupling high strength?
  - Is "another module in the same deployable" high distance?
- Volatility "high, low or unknown" has no threshold either. Did `app.py` changing 11 times in 12 months count as high?
- Two agents would reach different verdicts on the same code, and this is the core decision of the skill.
- **Fix:** Add a short paragraph under the table:
  > Cut points. Strength: contract and model are low; functional and intrusive are high; model coupling across a deployable counts as high (step 4, item 3). Distance: same package or closer is low; another package, deployable or repository is high. Volatility: high if a file at either end is in step 3's most-changed list, the two ends co-changed 3+ times, or the user says it changes often; low if neither end changed in a window with 50+ used commits; otherwise unknown.

### 4. Step 5 is written for pairs, so three of the candidate types can't be judged (high)
Step 4 items 5 and 6 (lines 124–125), line 127, step 5 (lines 131–141), and the table cell at line 49.

- **Problem:** Every field in step 5 assumes two ends: "Ends: `file:line` for both sides", "what both sides know", "the line that shows it".
  - A junk drawer is one module whose members share no knowledge, so it has no ends, no knowledge sentence and no strength line.
  - A "questionable pattern repeated three times" and a "new layer" (line 127) also have no slot.
  - An agent that follows step 5 literally drops all of these. One that doesn't has to invent fields.
- **Related contradiction:** Line 49 says to fix a junk drawer "if large or volatile". Line 141 says "Only 'unbalanced and volatile' becomes a finding". A large, stable junk drawer is a fix under one rule and tolerated under the other.
- **Fix:**
  - Change line 49 to "Junk drawer: fix it if volatile".
  - Add after line 139:
    > For a junk drawer, record instead: the module; its groups of members and the unrelated callers of each; a change scenario (what change makes a reader wade through unrelated code); verdict. For a repeated pattern or a new layer, list its `file:line` instances and count, then judge the coupling it creates with the fields above. A layer that adds distance without lowering strength is a finding when its change scenario touches more files than it would without the layer.
  - The report heading at line 181 (`<module A> ↔ <module B>`) also needs a one-module form.

### 5. Scope handling breaks when the skill is triggered without arguments, or given notes, a module name or a git range (high)
Lines 4, 9, 63 and 76.

- **Problem 1:** `argument-hint` invites `[notes on what changes often]` after the scope. Line 9 then treats all of `$ARGUMENTS` as the scope (`Scope: src/billing prices change weekly`), and line 76 passes "the scope path" to the script.
- **Problem 2:** When the model invokes the skill itself, `$ARGUMENTS` is often empty even though the user named a directory in the conversation. Line 9 then says "audit the current repository", which widens the scope against the user's wishes.
- **Problem 3:** A module name isn't a path. `git log -- billing` on a path that doesn't exist returns nothing without any error, so the agent reports "0 commits".
- **Problem 4:** For a git range, step 3 gives no instruction at all. If run naively, the range's own commits become co-change evidence for the coupling they added, which is circular.
- **Fix:** Rewrite line 9:
  > Arguments: `$ARGUMENTS`. The first word is the scope (a path, a module name or a git range); anything after it is the user's notes on what changes often, which count as volatility evidence ("the user said"). With no arguments, use the scope the user named in the conversation; if they named none, audit the current repository.

  Add to step 3:
  > For a module name, find its path first. For a git range A..B, set `REV=A`, set `SCOPE` to the common parent of `git diff --name-only A..B` (or `.`), and look only at rows that contain files the range touched. If the first line says 0 commits, check the path before concluding anything.

### 6. Step 6 contradicts itself and step 5 (medium)

- **(a) Line 153 against line 157.** Line 153 allows "Introduce a new contract (a DTO, an interface, …)". Line 157 says "Never recommend an interface with one implementation". A newly introduced contract interface almost always starts with one implementation, so the agent can't follow both.
  - **Fix:** change line 157 to "an interface with one implementation inside the same deployable", or add "(except a contract required by step 6, item 7)".
- **(b) Line 147 can never apply to a finding.** "Leave it … when volatility is low" sits in the fix ladder, but by line 141 a finding is volatile or of unknown volatility. Low-volatility cases are already "Tolerated".
  - **Fix:** delete item 1 and move its advice to the Tolerated section ("one line each, with the reason it can stay; suggest a one-line comment recording the constraint if useful").
- **(c) Line 149 against line 159.** "Merge modules that always change together" conflicts with line 159, which makes "splitting or merging deployables" the user's decision.
  - **Fix:** change line 149 to "Merge modules within one deployable that always change together; merging deployables goes under 'Questions for you'."
- **(d) Line 145 states something untrue.** "Earlier ones add less code" is wrong as written: item 5 (delete the duplicate) removes code, and item 3 (merge modules) can be large.
  - **Fix:** "Earlier ones add less structure."

### 7. "Read-only" is stated only in the description, and the report has no stated destination (medium)
Line 3 ("Read-only unless the user asks for changes") and line 174.

- **Problem:** The body never tells the agent not to edit anything during steps 1–8. The description is a trigger, not a place for behaviour rules.
- Step 8 says "Write the report" without saying whether that means a reply or a file. If a file, it doesn't say which path. Writing a file would itself break read-only.
- **Fix:** Add one line under the scope line (line 9): "Steps 1–8 are read-only: don't edit, create or delete files, stage, commit or switch branches. Give the report as your reply; write it to a file only if the user asks."

### 8. "Module", "boundary" and "function" each carry several meanings (medium)

- **"Module" has three meanings:**
  - line 40: one rung of the distance scale, between "class or file" and "deployable";
  - line 56: a unit "at every level: services, packages, classes and functions";
  - line 70: "the level the user works at".
- **Order:** the definition (line 56) comes after 15 uses of the word.
- **"Boundary"** means an edge everywhere except line 54 ("unrelated things in one boundary"), where it means a container.
- **"Function"** at line 56 ("has a function you can state") collides with the "same function" distance rung and the "Functional" strength level.
- **Mixed names for the same things:**
  - The script prints "directories" while the prose says "modules" (line 112).
  - Line 64 and line 178 say "not audited"; line 195 says "Not checked".
  - The two sides are called "provider/consumer" (table), "sides" (lines 134, 165) and "ends" (lines 131–133).
- **Fix:**
  - Move line 56 to the top of "The model" and rewrite it: "A module is any unit with a purpose you can state without listing its contents, a public interface, and the potential to be built and tested on its own: a service, package, class or function. Its boundary is its edge; strength is what crosses it."
  - Rename the distance rungs: "same function → same class or file → same package → another package in the same deployable → another deployable → another repository, team or organisation".
  - Line 54: change "in one boundary" to "in one module".
  - Pick "Not checked" everywhere.
  - Pick "ends" everywhere outside the table.

### 9. The history-window rules are underspecified and clash with each other (medium)
Lines 105, 113, 114 and 178.

- **Problem:** "Fewer than about 50 commits in the window" doesn't say which count: the total or the used commits? The repo or the scope? For flask the original prints 57, but only 44 commits have any file left after filtering, and only 37 once CI configuration is also filtered.
- The skill never says to widen the window, although the function takes a second argument for it. On flask, widening helps: 12 months gives 57 non-merge commits, 48 months gives 404. The template also hardcodes "12 months".
- Line 113 ("A file nobody has touched in a year is low volatility") conflicts with line 114 for a dormant repo: everything is untouched, and the history is also too thin.
- **Fix:**
  - Line 114: "If the first line shows fewer than about 50 *used* commits, rerun with `SINCE=36.months`. If still under 50, say so and mark volatility unknown."
  - Line 113: "…untouched in a window with 50+ used commits is low volatility."
  - Line 178: `History: <N used commits over <window>>`.

### 10. The description will trigger on requests that aren't about coupling, and miss some that are (medium)
Line 3.

- **Over-triggering:** "complexity or maintainability" will fire on "reduce the complexity of this function" or "make this more maintainable". "Check what a recent agent session added to a codebase" will fire on "review what you just did", which overlaps with ordinary code review and bug hunting.
- **Under-triggering:** it lacks the words users actually say: "changes ripple", "every change touches five files", "shotgun surgery", "distributed monolith", "dependencies between modules or services", "big ball of mud".
- "Read-only unless …" uses description space for a behaviour rule (see #7).
- **Fix:**
  > `description: Audit a repo, directory, module or git range for unbalanced coupling (knowledge shared across more distance than its rate of change can afford) and report a few evidence-backed findings, each with the smallest fix. Use when asked about coupling, modularity, module or service boundaries, architecture erosion, a distributed monolith, why one change keeps forcing edits elsewhere, or what structure a recent agent session added. Not for line-level code review, bug hunting, style, or the complexity of a single function.`

### 11. Instructions an agent could read two ways (medium)

- **Line 64.** "Audit the two or three riskiest areas": "riskiest" is undefined, and step 3, which would tell the agent, runs after this choice. The ~200-file limit also only covers the "Nothing" case, not a large path.
  - **Fix:** "If the scope has more than about 200 source files, run steps 2 and 3, then audit the two or three modules with the most cross-module co-change; list the rest under Not checked."
- **Line 70.** "List the modules at the level the user works at": the agent can't know this level. It also isn't clear whether the map belongs in the report, because the template has no section for it.
  - **Fix:** "List the modules one level below the scope … Keep the map in your notes; it is not part of the report."
- **Line 125.** "A questionable pattern": questionable by what standard? It isn't one of the strength levels.
  - **Fix:** "Any coupling from items 2–5 that already appears three or more times."
- **Line 127.** "Tests edited so that new behaviour passes": intentional behaviour changes also require edited tests.
  - **Fix:** "Existing assertions loosened or deleted so the change passes."
- **Lines 137 and 141.** Can volatility labelled "assumption" make a candidate "unbalanced and volatile"?
  - **Fix:** add "An assumption counts as unknown for the verdict."
- **Lines 139 and 141.** The three verdicts don't cover "unbalanced, volatility unknown" for anything except high strength at high distance. The sentence "Only X becomes a finding, plus Y, which goes…" is also hard to parse.
  - **Fix:** "Two kinds of candidate become findings: unbalanced and volatile; and high strength at high distance with unknown volatility, reported with that uncertainty stated. Every other unbalanced candidate goes under Tolerated, with its volatility."
- **Line 171.** "List the rest in one line each": the agent isn't told where.
  - **Fix:** add `## Also found (one line each)` to the template.

### 12. Cuts and moves, about 35–40 lines, roughly 18% (low to medium)

- **Line 11, heading.** "Read this first:" adds nothing because the section is already first. Use "## You are the risk".
- **Line 13, unsourced statistics.** An agent may repeat them in its reports. Keep only the behaviours (see #13 for the wording).
- **Line 38, "Within a level…".** No later step uses it, and it duplicates "call A before B" from line 35. Cut it, or use it explicitly as a tie-breaker when ranking findings.
- **Line 44, the XOR formula.** The table at lines 46–49 carries the same rule more clearly. Cut it, or keep the formula as one line under the table.
- **Padding warnings.** These appear four times (lines 21, 23, 172 and 199). Keep 23 and 172, and trim 199 to "No generic advice or filler."
- **"Never split cohesive code to make files smaller".** This appears at both 53 and 157 (and step 7 checks it). Keep 157 and the check.
- **Line 108, "Ignore generated files…".** Fold this into the noise filter instead.
- **Move the script into the skill folder.**
  - Put it in `scripts/cochange.py` with arguments and call it from step 3 in one line: `python3 "${CLAUDE_SKILL_DIR}/scripts/cochange.py" <path> --since 12.months --rev HEAD`.
  - I confirmed that this Claude Code build (2.1.337) substitutes `${CLAUDE_SKILL_DIR}` in skill text.
  - This saves about 25 lines of context on every load and makes the script testable on its own. The cost is that the skill becomes more than one file.

### 13. Language (low)

- **Line 13.** "Measured over many repositories, agent-written code grows longer, duplicates more, erodes structurally faster than human code…" has three problems. The opening phrase is a dangling modifier (the code wasn't measuring anything). "Duplicates more" has no object. "Than human code" binds only to "erodes".
  - **Fix:** "Agent-written code tends to be longer and more duplicated than human code, to erode structurally faster, and to gain abstractions nobody asked for."
- **Line 48, "Distributed mud".** It reads like a clipped phrase. Use "Distributed big ball of mud", or Khononov's "global complexity".
- **Line 54.** "in one boundary" should be "in one module" (see #8).
- **Line 56.** "has a function you can state" should be "has a purpose you can state" (see #8).
- **Line 112.** "the best evidence … you'll get. It is measured, not inferred." This overclaims; release and dependency-bump commits produce co-change too. Add the caveat from #2.
- **Spelling.** It is consistently British (behaviour, organisation, practise), which is good; keep it that way.

### 14. The report template and step 6 don't match (low)

- **Line 187.** The "Smallest fix" line omits "which change scenario becomes cheaper", which line 155 requires.
  - **Fix:** `- Smallest fix: <what moves where>. Functional → contract, distance unchanged, about +20/−60 lines. Makes <scenario> touch 1 file instead of 3.`
- **Line 178.** It duplicates the "Not checked" section with "Not audited: <what>", and hardcodes "12 months" (see #9).

### 15. Smaller script robustness points (low)

- If the scope path doesn't exist, or the directory isn't a git repo, the output is "0 commits" and no error appears in the Python output. Add to the prose: "If the first line says 0 commits, check the path and that you are in the repo root."
- Git quotes non-ASCII paths by default (`"src/caf\303\251.py"`), which defeats the extension filters. The replacement script fixes this with `-c core.quotePath=false`.
- With renames detected, a file renamed inside the window splits its history across two names. Mention it, or ignore it.
- **Keep the braces:** this Claude Code build substitutes bare `$1`/`$2` in skill text with the skill's arguments (I found the regex `\$(\d+)(?!\w)` in the 2.1.337 binary). The original's `${1:-.}` and `${2:-12.months}` are safe only because of the braces; "simplifying" them to `"$1"` would splice the user's arguments into the script. The replacement script avoids positional parameters entirely.
- **Markdown rendering:** fine. Both tables are valid GFM, including the empty header cell at line 46. The fenced report template contains no triple backticks, so the nested fences close correctly. An empty `$ARGUMENTS` renders as a literal ` `` `, which is harmless.

## What the file does well (keep these)

- **The "you are the risk" list (lines 15–21).** It names the agent's own failure modes, and each one is blocked by a specific later rule. That is the skill's best idea.
- **Permission to find nothing.** "No significant imbalance found" is explicitly a legitimate result.
- **The strength table (lines 31–36).** Its signals are concrete and searchable in code, not adjectives.
- **The evidence fields in step 5:**
  - `file:line` taken from files the agent actually opened;
  - banned words in the knowledge sentence;
  - volatility with a named source;
  - the rule "If you can't write [a change scenario], drop the candidate".
- **The duplicate test in step 4, item 4 (line 123).** "Would both copies have to change for the same reason?" guards against DRY merges that create coupling.
- **Step 6.** The fix ladder is ordered by how much it adds, every fix carries a +/− line count, and the "Never recommend" list (line 157) blocks the forwarding wrapper and the one-implementation interface.
- **The "Questions for you" split (line 159).** Decisions about deployables, ownership and subdomains go back to the user instead of being guessed.
- **The step 7 self-check, the cap of seven findings and the ~150-line limit.**
- **Step 9's test rule:** "fix the code, not the test, unless the test itself encodes the coupling", followed by "show the test change".
- **The ideas behind the script, which are sound:**
  - `--full-diff`, so changes across the boundary are visible;
  - skipping commits that touch more than 30 files;
  - normalising each pair by its less-changed file;
  - `${1:-.}` written with braces, which is safe from argument substitution.
  - It runs in about 40 ms on flask.
- **The voice.** The prose is plain and direct throughout; keep it that way when editing.
