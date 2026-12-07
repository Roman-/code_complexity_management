#!/usr/bin/env python3
"""Measure how often the lines holding one piece of knowledge changed.

Counts distinct days, not commits, in a history window, and leaves out:
  - the commit that created the lines (the oldest commit `git log -L` finds for them);
  - with --range A..B, commits inside the audited range (a change is not evidence for itself);
  - commits you pass with --exclude, after reading them: sweeps (formatting, typing,
    renames, version drops), comment or docstring edits, and changes the other end
    does not rely on.
Commits that touch many files, or whose subject looks like a sweep, are marked
"review". The script never drops a commit on its size or subject alone: a large
refactor can change the knowledge, so read the diff and decide.

If the commit that created the lines also deleted code elsewhere, the lines may have
moved here, and `git log -L` cannot follow them. The script marks that MOVED? and
rates the lines UNKNOWN unless what it did count already makes them HIGH.

Prints one line per commit, a rating, and the exact text to put in the report.
Run it from the repository root (or pass --repo). It only reads; every git call uses
-c gc.auto=0. It refuses a shallow clone (history is cut) and, unless you pass
--allow-fetch, a partial clone (git log -L downloads file contents; tell the user first).
Exit codes: 0 = rated, 2 = usage, git, shallow or partial-clone error.
"""
import argparse
import re
import subprocess
import sys

from cochange import compile_noise, read_history, usable, is_thin, GitError

HIGH_DAYS = 3   # high at 3 or more distinct days; reference/model.md and check_report.py agree (tests check)
SWEEPY = re.compile(r"\b(format|formatting|lint|ruff|black|isort|prettier|flake8|pylint|mypy|pyright|typing|type hints?|"
                    r"annotations?|docstrings?|comments?|typos?|spelling|whitespace|rename|bump|release|version|"
                    r"drop python|pyupgrade|pre-commit|cleanup|clean up|refactor)\b", re.I)


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="file holding the knowledge, relative to the repo root")
    p.add_argument("--lines", required=True, help="line range START,END in the current file: the whole function or block")
    p.add_argument("--since", default="12.months", help="same window as cochange.py (widen both together)")
    p.add_argument("--range", dest="audited", default="", metavar="A..B",
                   help="auditing a git range? commits inside it are not counted")
    p.add_argument("--exclude", default="", help="comma-separated hashes you read and decided not to count")
    p.add_argument("--max-files", type=int, default=30, help="commits touching more files are marked for review")
    p.add_argument("--ignore", default="", help="the same --ignore you gave cochange.py, so both judge thin history alike")
    p.add_argument("--allow-fetch", action="store_true", help="permit blob downloads in a partial clone")
    p.add_argument("--repo", default=".", help="repository root (default: current directory)")
    return p.parse_args(argv)


def git(a, *args, check=True):
    r = subprocess.run(["git", "-C", a.repo, "-c", "gc.auto=0", *args], capture_output=True, text=True, errors="replace")
    if check and r.returncode:
        sys.stderr.write(r.stderr)
        print("GIT FAILED: " + " ".join(args[:3]) + " ...")
        sys.exit(2)
    return r.stdout


def deleted_elsewhere(a, h):
    """Lines the commit deleted in files other than a.file, and those files."""
    total, files = 0, []
    for line in git(a, "diff-tree", "--no-commit-id", "-r", "--numstat", "--no-renames", "--root", h).splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[2] != a.file and parts[1].isdigit() and int(parts[1]):
            total += int(parts[1])
            files.append(parts[2])
    return total, files


def main(argv=None):
    a = parse_args(argv)
    if git(a, "rev-parse", "--is-shallow-repository").strip() == "true":
        print("SHALLOW CLONE: history is cut, so volatility cannot be measured. Label it unknown, "
              "or ask the user to fetch the full history.")
        sys.exit(2)
    if git(a, "config", "--get-regexp", r"remote\..*\.promisor", check=False).strip() and not a.allow_fetch:
        print("PARTIAL CLONE: git log -L will download file contents. Tell the user, then rerun with --allow-fetch.")
        sys.exit(2)
    m = re.fullmatch(r"(\d+),(\d+)", a.lines)
    if not m or not 0 < int(m.group(1)) <= int(m.group(2)):
        print("--lines takes START,END, for example --lines 40,62")
        sys.exit(2)
    start, end = m.groups()
    print(f"volatility of {a.file} lines {start}-{end}, since {a.since}, through HEAD", flush=True)
    if a.allow_fetch:
        print("(partial clone: the first run may take minutes while git downloads file contents)", flush=True)
    fmt = ["--no-merges", "-s", "--format=%h %cd %s", "--date=short", f"-L{start},{end}:{a.file}", "HEAD"]
    window = [([*l.split(" ", 2), ""])[:3] for l in git(a, "log", f"--since={a.since}", *fmt).splitlines() if l.strip()]
    full = [l for l in git(a, "log", *fmt).splitlines() if l.strip()]
    origin = full[-1].split(" ", 1)[0] if full else None
    try:
        thin = is_thin(usable(read_history(a.repo, "HEAD", a.since), compile_noise(a.ignore), a.max_files)[2])
    except GitError as e:
        print(f"GIT FAILED: {e}")
        sys.exit(2)
    in_range = set()
    if a.audited:
        in_range = {h[:7] for h in git(a, "rev-list", a.audited).split()}
    excluded = {h.strip()[:7] for h in a.exclude.split(",") if h.strip()}

    counted, moved = [], None
    for h, d, subj in window:
        nfiles = len([f for f in git(a, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", h).splitlines() if f])
        if h == origin:
            lost, files = deleted_elsewhere(a, h)
            status = "not counted: created these lines"
            if lost >= max(1, min(5, int(end) - int(start) + 1)):
                moved = (h, lost, files)
                status += f"  <- MOVED? the same commit deleted {lost} lines in {', '.join(files[:3])}"
        elif h[:7] in in_range:
            status = "not counted: inside the audited range"
        elif h[:7] in excluded:
            status = "not counted: excluded by you"
        else:
            counted.append((h, d))
            why = [f"touches {nfiles} files"] if nfiles > a.max_files else []
            why += ["subject looks like a sweep"] if SWEEPY.search(subj) else []
            status = "counted" + (f"  <- review ({'; '.join(why)}): --exclude it if it only reformats, retypes, "
                                  f"renames or edits comments" if why else "")
        print(f"  {d} {h} {subj[:60]!r} {status}")
    if not window:
        print("  no commits touched these lines in the window")
    unknown_ex = excluded - {h[:7] for h, _, _ in window}
    if unknown_ex:
        print(f"WARNING: --exclude names commits not in this list: {', '.join(sorted(unknown_ex))}")

    days = sorted({d for _, d in counted})
    hashes = [h for h, _ in counted]
    n = len(days)
    if n >= HIGH_DAYS:
        rating = f"HIGH ({HIGH_DAYS} or more days)"
    elif moved:
        rating = (f"UNKNOWN (the lines may have moved here in {moved[0]}, and their history before it is not "
                  f"counted: leave the volatility unknown, and name {moved[0]} in the record)")
    elif n == 0 and not thin:
        rating = "LOW (0 days in a window that is not thin)"
    elif n == 0:
        rating = "UNKNOWN (0 days, but the history is thin; widen --since)"
    else:
        rating = f"UNKNOWN (1-{HIGH_DAYS - 1} days: a Question, not a Finding)"
    print(f"counted: {len(hashes)} commit{'s' if len(hashes) != 1 else ''} on {n} distinct day{'s' if n != 1 else ''}")
    print(f"review the diffs with: git -c gc.auto=0 show HASH -- {a.file}")
    print(f"rating: {rating}")
    listed = f"({', '.join(hashes)})" if hashes else f"in {a.since}"
    dropped = sorted(h for h, _, _ in window if h[:7] in excluded)
    tail = f" excluding {', '.join(dropped)}" if dropped else ""
    print(f"report as: measured: {n} day{'s' if n != 1 else ''} {listed} over `{a.file}:{start}-{end}`{tail}")


if __name__ == "__main__":
    main()
