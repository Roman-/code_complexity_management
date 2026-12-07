---
name: coupling-audit-lite
description: Quick coupling check for a repo, directory or git range. It finds knowledge shared across more distance than its rate of change can afford, and reports a few evidence-backed findings, each with the smallest fix. Use when asked about coupling, module boundaries, or why one change keeps forcing edits elsewhere. Not for line-level review or bug hunting.
argument-hint: "[path | git-range] [notes: what changes often]"
---

# Coupling audit (lite)

## Arguments and ground rules

- **Arguments.** The scope is the first word of `$ARGUMENTS`, and anything after it is the user's notes. If that word isn't a path or a range, treat it all as notes. With no scope, use the one the user named, or the whole repository.
- **Read-only.** Don't change anything until the user asks for fixes.
- **Git.** Run git as `git -c gc.auto=0`.
- **Evidence.** You are a coding agent, auditing for coding agents' mistakes:
  - duplicated rules;
  - code split into separate files that is still entangled;
  - abstractions nobody needed.

  So every claim needs evidence someone else can check: a quoted line, a commit hash, or the user's words. "No candidate passed the evidence rules" is a valid result.

## The model (Khononov)

**Strength** is what crosses a boundary:

| Level | What crosses | Counts as |
|---|---|---|
| Contract | an interface designed for integration | low |
| Model | internal domain objects passed across | high only across deployables |
| Functional | the same rule in two places, or a required call order, or shared mutable state | high |
| Intrusive | private names, another module's tables or files, or parsed log or error text | high |

**Distance** has three levels:

- **Low:** within one package.
- **Medium:** another package in the same deployable.
- **High:** another deployable, repo or team, or third-party code.

A folder is not a package. High distance needs a fact: a manifest, CODEOWNERS, or the user.

**Volatility** is always labelled:

- `user:` their words;
- `docs:` an ADR or README saying the knowledge will change, or is frozen;
- `measured:` the number of distinct days on which the knowledge's lines changed, with hashes, from:

  `git -c gc.auto=0 log --since=12.months --no-merges -s --format='%h %ad %s' --date=short -LSTART,END:FILE`

  Count only commits that changed what the other end relies on: not the creating commit, sweeps, or comment edits. Use the same window as step 2.
- `unknown`.

How to rate it:

- **High:** 3 or more days, or the user or docs say it changes.
- **Low:** 0 days in a history that isn't thin, or the user or docs say it is frozen.
- **Unknown:** anything else.

File churn is not knowledge churn.

**Unbalanced** means either of these:

- high strength at medium or high distance;
- a junk drawer: unrelated members with unrelated callers, in one module.

## Steps

**1. Map.** Read ADRs, AGENTS.md or CLAUDE.md, READMEs and CODEOWNERS. List the modules one level below the scope as path prefixes, starting at the top source package (`src/app/`, not `src/`). Use packages or larger units as prefixes: files inside one package are low distance, even if the script tags them CROSS.

For a git range A..B, audit only the coupling the range added or strengthened. Run the script below with `REV=A`, and also run `git -c gc.auto=0 diff --shortstat A B`. Many insertions with few deletions is a place to look, not evidence.

**2. Measure.** Set the variables and run:

```bash
SCOPE=.           # the path being audited; "." = whole repo. Counts always cover the whole repo.
MODULES=''        # module path prefixes from your module map, space-separated; empty = pairs are only tagged DIR
REV=HEAD          # auditing a git range A..B? use A, so the change is not evidence for itself
SINCE=12.months   # if the output says THIN HISTORY, rerun with 36.months
IGNORE=''         # regex for generated, data or manifest files, e.g. '\.json$|^data/|(^|/)(pyproject\.toml|package\.json)$'
MAXFILES=30       # commits touching more files are sweeps and are skipped; raise it if commits bundle data with code
set -o pipefail
git -c core.quotePath=false -c gc.auto=0 log "$REV" --since="$SINCE" --no-merges --no-renames --name-only --format='@@%cd' --date=short |
SCOPE="$SCOPE" MODULES="$MODULES" IGNORE="$IGNORE" MAXFILES="$MAXFILES" python3 -c '
import os, sys, re, collections, itertools
env, norm = os.environ, os.path.normpath
scope = norm(env["SCOPE"]); scope = "" if scope == "." else scope
mods = sorted((norm(m) for m in env["MODULES"].split()), key=len, reverse=True)
noise = r"(^|/)(tests?|spec|__tests__|__snapshots__|fixtures)/|(^|/)test_[^/]*$|_test\.|\.(test|spec)\.|(^|/)\.github/|(^|/)\.pre-commit-config\.ya?ml$|\.lock$|-lock\.(json|ya?ml)$|(^|/)go\.sum$|(^|/)requirements([^/]*\.(txt|in)$|/)|\.(md|rst|svg|png|jpg|gif|csv|snap)$"
noise = re.compile(noise + ("|" + env["IGNORE"] if env["IGNORE"] else ""), re.I)
under = lambda f, p: f == p or f.startswith(p + "/")
label = lambda f: next((m for m in mods if under(f, m)), f.rpartition("/")[0])
commits, cur = [], None
for line in sys.stdin:
    line = line.strip()
    if line.startswith("@@"): cur = []; commits.append((line[2:], cur))
    elif line and cur is not None: cur.append(line)
if not commits: print("NO COMMITS: check REV and SINCE, and any git error above"); sys.exit()
cap = int(env["MAXFILES"]); big = sum(len(f) > cap for _, f in commits)
kept = [(d, {x for x in f if not noise.search(x)}) for d, f in commits if len(f) <= cap]
used = [(d, f) for d, f in kept if f]
churn, pairs, pairdays = collections.Counter(), collections.Counter(), collections.defaultdict(set)
for d, files in used:
    churn.update(files)
    for p in itertools.combinations(sorted(files), 2): pairs[p] += 1; pairdays[p].add(d)
days = sorted({d for d, _ in used}) or ["-"]
print(f"{len(commits)} commits: {len(used)} used, on {len(days)} distinct days ({days[0]} to {days[-1]}); {big} skipped for touching >{cap} files; {len(kept) - len(used)} touched only tests, docs or ignored files")
if len(days) < 20 or len(used) < 50: print("THIN HISTORY: rerun with SINCE=36.months; if already 36, git cannot tell you volatility")
print("\n== most changed files in scope (commits)")
top = [c for c in churn.most_common() if not scope or under(c[0], scope)][:15]
for f, n in top: print(f"{n:4} {f}")
if not top: print("   none: does SCOPE exist?")
print("\n== pairs changed together: commits, distinct days, share of the less-changed file")
shown = 0
for (a, b), n in pairs.most_common():
    if n < 3 or shown >= 25: break
    if (not scope or under(a, scope) or under(b, scope)) and n / min(churn[a], churn[b]) >= 0.3:
        same = label(a) == label(b)
        tag = ("same-module" if same else "CROSS") if mods else ("same-dir" if same else "DIR")
        print(f"{n:4} {len(pairdays[a, b]):3}d {n/min(churn[a], churn[b]):4.0%} {tag:11} {a}  <->  {b}"); shown += 1
if not shown: print("   none")
' || echo "GIT FAILED: the counts above are incomplete"
```

If it says THIN HISTORY, rerun with `SINCE=36.months`. If it is still thin, measured volatility is unknown.

A pair is a pointer, not proof. Read the commit subjects before relying on one.

**3. Find candidates.** Look for:

- CROSS pairs;
- imports of private or internal names;
- the same non-trivial literal in two modules, outside tests;
- queries against another module's tables or files;
- a module whose members don't reference each other and whose callers are unrelated.

Names, sizes and import counts say where to look, never what is wrong.

**4. Judge.** Open both ends and read whole functions. For each candidate, record:

- `path:line` plus the exact line at each end. The consumer's line must *use* the knowledge; an import is never the quote.
- An identifier, literal or table that appears at both ends.
- Strength, distance and labelled volatility.
- A commit in which both ends changed together, or a change labelled `hypothetical`.
- What fails if one end is missed: a compile error, a test, or nothing.

Copies are the same knowledge only if a commit changed both, or the user or docs say they must agree. Otherwise ask, "Must X and Y stay equal?" Never merge copies on looks alone.

Verdicts:

- **Finding:** unbalanced, with high volatility and a real commit.
- **Already broken:** copies that already disagree, whatever the volatility or distance.
- **Question:** unbalanced, but the volatility is unknown or the change is hypothetical.
- **Tolerated:** unbalanced, with low volatility.
- **Dropped:** everything else.

**5. Fix.** Take the lowest rung that works:

1. Move the code to its only user.
2. Delete a duplicate and call the owner.
3. Use the existing public interface.
4. Pass fewer fields.
5. Split a junk drawer by moving each group to its callers.
6. Merge packages in one deployable that always change together.
7. Add something new, only across a medium- or high-distance boundary, and say why rungs 1–4 fail.

For each fix, give the lines it deletes, and destinations that exist ("new" for rung 7). Changes that cross deployables, choose sync or async, or settle ownership go to the user as questions.

**6. Verify.**

1. Grep that each quote is on its cited line.
2. Check that `git -c gc.auto=0 show --stat --format= HASH -- FILE_A FILE_B` lists both ends.
3. Give a fresh subagent only the draft and the repository path, with this brief: "Another agent wrote this coupling report. Open both ends of each finding and try to refute it. Answer KEEP or DROP with path:line evidence. Change nothing; run git as `git -c gc.auto=0`."
4. Move each DROP to Dropped. If you can't start a subagent, write "verified by the author only".

**7. Report.** At most 5 findings, and under 900 words. Each finding gives:

- its ends with quotes;
- strength and distance;
- volatility;
- the History commit;
- what fails if one end is missed;
- the fix and its rung;
- one `Check:` command the user can run.

Then add these sections, leaving out any that are empty: Already broken, Questions for you, Tolerated, Dropped, Not checked.

**If asked to apply fixes.**

- Take one finding at a time.
- If no test covers both ends, ask first.
- Run the tests before and after, and report `git -c gc.auto=0 diff --shortstat`.
- Stop if your diff touches a test file, and show the user the change.
- Wait for the user's go-ahead before the next finding.
