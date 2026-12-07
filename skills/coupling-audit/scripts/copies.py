#!/usr/bin/env python3
"""List function, method and class names defined in more than one file.

A name defined twice is a pointer, not proof: it may be an override, an
interface implementation, or two decisions that only look alike. Open both
definitions and compare them; copies that already disagree are the
"Already broken" verdict.

Reads only tracked files (git ls-files), skips tests and common names, and
recognises Python, Ruby, JavaScript/TypeScript, Go, Rust, Kotlin, Swift and
PHP definitions, plus class names in most languages.
Exit codes: 0 = printed results, 2 = git failed.
"""
import argparse
import collections
import os
import re
import subprocess
import sys

from cochange import compile_noise

DEFS = [
    (r"\.(py|rb)$", r"^\s*(?:async\s+)?def\s+(?:self\.)?([A-Za-z_]\w*)"),
    (r"\.(js|jsx|ts|tsx|mjs|cjs)$", r"\bfunction\s*\*?\s*([A-Za-z_$][\w$]*)\s*\("),
    (r"\.(js|jsx|ts|tsx|mjs|cjs)$", r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>"),
    (r"\.go$", r"^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\("),
    (r"\.rs$", r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+([A-Za-z_]\w*)"),
    (r"\.(kt|kts|swift)$", r"\b(?:fun|func)\s+([A-Za-z_]\w*)\s*[(<]"),
    (r"\.php$", r"\bfunction\s+([A-Za-z_]\w*)\s*\("),
    (r"\.(py|rb|js|jsx|ts|tsx|go|rs|kt|swift|php|java|cs|scala|cpp|cc|hpp|h)$",
     r"^\s*(?:export\s+)?(?:public\s+|abstract\s+|final\s+|data\s+)*(?:class|struct|interface|trait|enum)\s+([A-Za-z_]\w*)"),
]
COMMON = set("""main init setup setUp tearDown run start stop get set put post delete update create handle handler
call apply execute process render build parse load save close open read write reset clear validate
toString equals hashCode String Error Meta Config Options Base new constructor default index view
decorator wrapper wrapped inner fn func callback cb and or the of to in is for with that this as
__init__ __call__ __repr__ __str__ __eq__ __hash__ __len__ __iter__ __getattr__ __enter__ __exit__""".split())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scope", default=".", help="path to search, relative to the repo root")
    p.add_argument("--min-files", type=int, default=2, help="report names defined in at least this many files")
    p.add_argument("--top", type=int, default=30, help="how many names to print")
    p.add_argument("--ignore", default="", help="extra regex for files to skip")
    p.add_argument("--repo", default=".", help="repository root (default: current directory)")
    a = p.parse_args(argv)
    r = subprocess.run(["git", "-C", a.repo, "-c", "core.quotePath=false", "-c", "gc.auto=0", "ls-files", "--", a.scope],
                       capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.stderr.write(r.stderr)
        print("GIT FAILED: check --scope and --repo")
        sys.exit(2)
    if not os.path.exists(os.path.join(a.repo, a.scope)):
        print(f"WARNING: {a.scope} does not exist in the working tree; check the spelling")
    noise = compile_noise(a.ignore)
    defs = [(re.compile(f), re.compile(d)) for f, d in DEFS]
    where = collections.defaultdict(list)
    files = [f for f in r.stdout.splitlines() if f and not noise.search(f)]
    for path in files:
        rules = [d for f, d in defs if f.search(path)]
        if not rules:
            continue
        try:
            with open(os.path.join(a.repo, path), errors="replace") as fh:
                for n, line in enumerate(fh, 1):
                    for d in rules:
                        m = d.search(line)
                        if m and m.group(1) not in COMMON and not m.group(1).startswith("test"):
                            where[m.group(1)].append((path, n))
        except OSError:
            continue
    multi = {k: v for k, v in where.items() if len({p for p, _ in v}) >= a.min_files}
    print(f"{len(files)} tracked source files searched; {len(multi)} names defined in {a.min_files} or more files")
    for name, locs in sorted(multi.items(), key=lambda kv: (-len({p for p, _ in kv[1]}), kv[0]))[:a.top]:
        print(f"{len({p for p, _ in locs}):3} {name}: " + "  ".join(f"{p}:{n}" for p, n in locs[:6])
              + ("  ..." if len(locs) > 6 else ""))
    if not multi:
        print("   none")


if __name__ == "__main__":
    main()
