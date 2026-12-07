#!/usr/bin/env python3
"""Mine git history for files that change together.

Run it from the repository root (or pass --repo). It only reads: every git call
uses -c gc.auto=0, and --no-renames keeps it from downloading file contents in a
partial clone.

Counts always cover the whole repository; --scope only filters what is printed.
Pair tags: CROSS (two modules), same-module, outside (a file in no module you
listed), or DIR/same-dir when you list no modules. "(gone)" marks a file that no
longer exists at --rev.
Exit codes: 0 = printed results, 2 = git failed or nothing to count.

volatility.py imports read_history, usable and is_thin from here, so both
scripts call the same history thin.
"""
import argparse
import collections
import itertools
import os
import re
import subprocess
import sys

THIN_DAYS, THIN_COMMITS = 20, 50  # fewer distinct days or used commits than this is THIN HISTORY
NOISE = (
    r"(^|/)(tests?|spec|__tests__|__snapshots__|fixtures)/|(^|/)test_[^/]*$|_test\.|\.(test|spec)\."
    r"|(^|/)\.github/|(^|/)\.pre-commit-config\.ya?ml$|\.lock$|-lock\.(json|ya?ml)$|(^|/)go\.sum$"
    r"|(^|/)requirements([^/]*\.(txt|in)$|/)|\.(md|rst|txt|svg|png|jpg|gif|csv|snap)$"
    r"|(^|/)(pyproject\.toml|setup\.cfg|tox\.ini|noxfile\.py|MANIFEST\.in|package\.json|tsconfig[^/]*\.json"
    r"|Cargo\.toml|go\.mod|Gemfile|pom\.xml|build\.gradle(\.kts)?|\.gitignore|\.editorconfig|CHANGE(S|LOG)(\.[a-z]+)?)$"
)


class GitError(Exception):
    pass


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, "-c", "core.quotePath=false", "-c", "gc.auto=0", *args],
                       capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise GitError(r.stderr.strip())
    return r.stdout


def is_shallow(repo):
    return git(repo, "rev-parse", "--is-shallow-repository").strip() == "true"


def compile_noise(extra=""):
    return re.compile(NOISE + ("|" + extra if extra else ""), re.I)


def read_history(repo, rev, since):
    """[(commit date, [files])] for non-merge commits in the window, newest first."""
    out = git(repo, "log", rev, f"--since={since}", "--no-merges", "--no-renames", "--name-only",
              "--format=@@%cd", "--date=short", "--")
    commits, cur = [], None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("@@"):
            cur = []
            commits.append((line[2:], cur))
        elif line and cur is not None:
            cur.append(line)
    return commits


def usable(commits, noise, max_files):
    """Drop sweeps (more than max_files files) and noise files. Returns (skipped, kept, used)."""
    big = sum(len(f) > max_files for _, f in commits)
    kept = [(d, {x for x in f if not noise.search(x)}) for d, f in commits if len(f) <= max_files]
    return big, kept, [(d, f) for d, f in kept if f]


def is_thin(used):
    return len({d for d, _ in used}) < THIN_DAYS or len(used) < THIN_COMMITS


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scope", default=".", help='path being audited, relative to the repo root; "." = whole repo')
    p.add_argument("--modules", nargs="*", default=[], metavar="PREFIX",
                   help="module path prefixes from your module map; without them pairs are tagged only DIR/same-dir")
    p.add_argument("--rev", default="HEAD", help="auditing a git range A..B? pass A, so the change is not evidence for itself")
    p.add_argument("--since", default="12.months", help="history window; if the output says THIN HISTORY, rerun with 36.months")
    p.add_argument("--ignore", default="", help=r"extra regex for generated or data files, e.g. '\.json$|^data/'")
    p.add_argument("--max-files", type=int, default=30,
                   help="commits touching more files are sweeps and are skipped; raise it if commits bundle data with code")
    p.add_argument("--top", type=int, default=25, help="how many pairs to print")
    p.add_argument("--pair", nargs=2, metavar="FILE",
                   help="instead of mining, list the commits in the window that changed both files")
    p.add_argument("--repo", default=".", help="repository root (default: current directory)")
    return p.parse_args(argv)


def shared_commits(a):
    logs = [git(a.repo, "log", a.rev, f"--since={a.since}", "--no-merges", "--format=%h %cd %s", "--date=short", "--", f)
            for f in a.pair]
    second = {l.split(" ", 1)[0] for l in logs[1].splitlines()}
    both = [l for l in logs[0].splitlines() if l.split(" ", 1)[0] in second]
    print(f"commits since {a.since} that changed both {a.pair[0]} and {a.pair[1]}: {len(both)}, "
          f"on {len({l.split(' ')[1] for l in both})} distinct days")
    for l in both:
        h = l.split(" ", 1)[0]
        n = len([f for f in git(a.repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", h).splitlines() if f])
        added = set(git(a.repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", "--no-renames",
                        "--diff-filter=A", h).split()) & set(a.pair)
        note = f"  <- created {', '.join(sorted(added))}: not a change" if added else (
            f"  <- touches {n} files: check it is not a sweep" if n > a.max_files else "")
        print(f"  {l[:90]}{note}")
    if not both:
        print("   none: widen --since, or the files change separately")


def main(argv=None):
    a = parse_args(argv)
    norm = os.path.normpath
    scope = norm(a.scope)
    scope = "" if scope == "." else scope
    mods = sorted((norm(m).rstrip("/") for m in a.modules), key=len, reverse=True)
    for path in ([scope] if scope else []) + mods:
        if not os.path.exists(os.path.join(a.repo, path)):
            print(f"WARNING: {path} does not exist in the working tree; check the spelling")
    noise = compile_noise(a.ignore)
    under = lambda f, p: f == p or f.startswith(p + "/")
    module = lambda f: next((m for m in mods if under(f, m)), None)

    try:
        if a.pair:
            return shared_commits(a)
        if is_shallow(a.repo):
            print("WARNING: SHALLOW CLONE: history before the cut is missing, so counts are low; measured volatility is unknown")
        commits = read_history(a.repo, a.rev, a.since)
        present = set(git(a.repo, "ls-tree", "-r", "--name-only", a.rev).splitlines())
    except GitError as e:
        print(e, file=sys.stderr)
        print("GIT FAILED: no counts. Check --rev, --repo and the error above.")
        sys.exit(2)
    if not commits:
        print(f"NO COMMITS in {a.rev} since {a.since}: check --rev and --since")
        sys.exit(2)
    big, kept, used = usable(commits, noise, a.max_files)
    churn, pairs, pairdays = collections.Counter(), collections.Counter(), collections.defaultdict(set)
    for d, files in used:
        churn.update(files)
        for p in itertools.combinations(sorted(files), 2):
            pairs[p] += 1
            pairdays[p].add(d)
    days = sorted({d for d, _ in used}) or ["-"]
    print(f"{len(commits)} commits: {len(used)} used, on {len(days)} distinct days ({days[0]} to {days[-1]}); "
          f"{big} skipped for touching >{a.max_files} files; {len(kept) - len(used)} touched only tests, docs, "
          f"manifests or ignored files")
    if is_thin(used):
        print("THIN HISTORY: rerun with --since 36.months; if it is already 36, git cannot tell you volatility")

    name = lambda f: f if f in present else f + " (gone)"
    print("\n== most changed files in scope (commits)")
    top = [c for c in churn.most_common() if not scope or under(c[0], scope)][:15]
    for f, n in top:
        print(f"{n:4} {name(f)}")
    if not top:
        print("   none: does --scope exist, and is the window wide enough?")

    print("\n== pairs changed together: commits, distinct days, share of the less-changed file")
    shown = 0
    for (x, y), n in pairs.most_common():
        if n < 3 or shown >= a.top:
            break
        share = n / min(churn[x], churn[y])
        if (not scope or under(x, scope) or under(y, scope)) and share >= 0.3:
            if mods:
                mx, my = module(x), module(y)
                tag = "outside" if mx is None or my is None else ("same-module" if mx == my else "CROSS")
            else:
                tag = "same-dir" if x.rpartition("/")[0] == y.rpartition("/")[0] else "DIR"
            print(f"{n:4} {len(pairdays[x, y]):3}d {share:4.0%} {tag:11} {name(x)}  <->  {name(y)}")
            shown += 1
    if not shown:
        print("   none")


if __name__ == "__main__":
    main()
