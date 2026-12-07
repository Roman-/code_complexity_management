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
