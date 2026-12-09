#!/usr/bin/env python3
"""Check a draft coupling-audit report against the repository, mechanically.

    python3 check_report.py DRAFT.md [--range A..B] [--allow-fetch] [--repo DIR]

Checks what an agent can get wrong while believing it is right:
  - every `path:line` exists, and the quote right after it is that whole line;
  - every commit hash exists (agents cite hashes from their surroundings);
  - each finding has two quoted ends in different files, a labelled volatility,
    a History commit that touches both ends (or the user's words), a fix rung,
    and a Check command;
  - measured volatility: at least one end measured high, each listed commit
    changed the measured lines and did not create them, and the commits fall on
    the claimed number of distinct days;
  - with --range, no History or volatility commit comes from inside the range;
  - a fix below the top rung names only paths that exist;
  - the caps on findings, entries and words.
It prints FAIL and WARN lines and exits 1 if anything failed. A pass means the
report is consistent with the repository, not that its judgements are right:
that is the fresh verifier's job. It reads the working tree, so run it with the
audited revision checked out. In a partial clone the line-history check needs
--allow-fetch (it downloads file contents); without it that check is skipped.
"""
import argparse
import os
import re
import subprocess
import sys

# The numbers below also appear in reference/report.md and reference/model.md;
# tests/test_skill_lint.py fails if they disagree.
MAX_FINDINGS, FINDING_WORDS = 5, 150   # at most 5 findings, each under 150 words
MAX_ENTRIES, ENTRY_WORDS = 4, 40       # at most 4 entries per other section, each under 40 words
TOTAL_WORDS = 900                      # the whole report, under 900 words
HIGH_DAYS = 3                          # measured volatility is high at 3 or more distinct days
TOP_RUNG = 7                           # the fix ladder has 7 rungs; only the top one adds anything new
MIN_FRAGMENT = 20                      # a quote shorter than its line needs this many characters (or half the line)
SECTIONS = ["Findings", "Already broken", "Questions for you", "Tolerated", "Dropped", "Not checked"]
CITE = re.compile(r"`([^`\s:]+):(\d+)(?:-(\d+))?`(?:[ \t]*`([^`\n]+)`)?")
HASH = re.compile(r"(?<![\w./:#-])([0-9a-f]{7,40})(?![\w-])")
MEASURED = re.compile(r"measured:\s*(\d+)\s*days?\s*(?:\(([^)]*)\)|in\s+\S+)?\s*over\s*`([^`\s:]+):(\d+)-(\d+)`")
SHORT_MEASURED = re.compile(r"measured:\s*(\d+)\s*days?\s*\(([^)]*)\)")
NO_EVIDENCE = "No candidate passed the evidence rules"
FILE_EXT = re.compile(r"\.(py|pyi|js|jsx|ts|tsx|mjs|go|rs|rb|java|kt|swift|cs|php|scala|c|h|cc|cpp|hpp|sql|sh|"
                      r"md|rst|txt|toml|ya?ml|json|cfg|ini|html|css|proto|graphql)$")
IDENTIFIER = re.compile(r"[A-Za-z_][\w.]{2,}")


class Checker:
    def __init__(self, repo, allow_fetch=False, audited=""):
        self.repo, self.fails, self.warns, self._files = repo, [], [], {}
        self.allow_fetch, self.in_range = allow_fetch, set()
        self.partial = bool(self.git("config", "--get-regexp", r"remote\..*\.promisor").stdout.strip())
        if audited:
            r = self.git("rev-list", audited)
            if r.returncode:
                self.fail(f"--range {audited}: git cannot resolve it")
            self.in_range = {h[:7] for h in r.stdout.split()}
            end = audited.split("..")[-1] or "HEAD"
            heads = [self.git("rev-parse", "--verify", "-q", x + "^{commit}").stdout.strip() for x in (end, "HEAD")]
            if heads[0] != heads[1]:
                self.fail(f"--range {audited}: {end} is not checked out, so quotes would be checked against other files")
        if self.git("diff", "--quiet", "HEAD", "--").returncode == 1:
            (self.fail if audited else self.warn)(
                "the working tree differs from HEAD: quotes are checked against the files, history against HEAD")

    def fail(self, msg):
        self.fails.append(msg)

    def warn(self, msg):
        self.warns.append(msg)

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, "-c", "gc.auto=0", *args],
                              capture_output=True, text=True, errors="replace")

    def lines(self, path):
        if path not in self._files:
            full = os.path.join(self.repo, path)
            if os.path.isfile(full):
                with open(full, errors="replace") as f:
                    self._files[path] = f.read().splitlines()
            else:
                self._files[path] = None
        return self._files[path]

    def is_path(self, p):
        """A cited token is a path if it has a slash or a dot, or names a file in the repository (Dockerfile)."""
        if p.startswith(("http", "www.")):
            return False
        return "/" in p or "." in p or os.path.isfile(os.path.join(self.repo, p))

    def created(self, h, path, line):
        """True if commit h is where path:line first appeared (None if the check had to be skipped)."""
        history = self.line_history(path, line, line)
        return None if history is None else bool(history) and h[:7] == history[-1]

    def commit_exists(self, h):
        return self.git("cat-file", "-e", h + "^{commit}").returncode == 0

    def touched(self, h):
        return set(self.git("diff-tree", "--no-commit-id", "--name-only", "-r", "--root", h).stdout.split())

    def commit_day(self, h):
        return self.git("show", "-s", "--format=%cd", "--date=short", h).stdout.strip()

    def line_history(self, path, a, b):
        """Abbreviated hashes of every commit that changed path:a-b, newest first, or None if skipped."""
        if self.partial and not self.allow_fetch:
            return None
        r = self.git("log", "--no-merges", "-s", "--format=%h", f"-L{a},{b}:{path}", "HEAD")
        return [h[:7] for h in r.stdout.split()] if r.returncode == 0 else []


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def norm_line(s):
    return norm(s).rstrip(",;{ ")


def hashes_in(s, exists):
    """Commit hashes cited in s. A token of only digits or only letters may be a number or a word,
    so it counts only if it names a commit: about 1 abbreviated hash in 27 is all digits."""
    return [h for h in HASH.findall(s) if (re.search(r"\d", h) and re.search(r"[a-f]", h)) or exists(h)]


def sections(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^## (.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def check_citations(c, text):
    for m in CITE.finditer(text):
        path, a, b, quote = m.group(1), int(m.group(2)), int(m.group(3) or m.group(2)), m.group(4)
        if not c.is_path(path):
            continue  # host:port and the like
        lines = c.lines(path)
        if lines is None:
            if "/" in path or FILE_EXT.search(path):
                c.fail(f"path does not exist: {path} (paths are relative to the repository root)")
            else:
                c.warn(f"not checked: `{path}:{a}` is not a file in the repository (a host and port?)")
            continue
        if not 1 <= a <= b <= len(lines):
            c.fail(f"{path}:{a}{'-' + str(b) if b != a else ''} is outside the file ({len(lines)} lines)")
            continue
        if quote:
            check_quote(c, path, a, b, quote, lines, strict=False)


def check_quote(c, path, a, b, quote, lines, strict):
    """strict: the quote must be the line (an end of a finding). Otherwise an identifier on the line also passes."""
    q, cited = norm_line(quote), [norm_line(l) for l in lines[a - 1:b]]
    if q in cited or (len(q) >= MIN_FRAGMENT and q in norm(" ".join(lines[a - 1:b]))):
        return
    if any(q and q in l and 2 * len(q) >= len(l) for l in cited):
        return  # at least half the line
    if not strict and IDENTIFIER.fullmatch(q) and any(re.search(rf"(?<![\w.]){re.escape(q)}(?![\w])", l) for l in cited):
        return  # a name on the cited line, used as a pointer
    if any(q and q in l for l in cited):
        c.fail(f'quote is a short fragment of {path}:{a}: "{quote[:60]}". Quote the whole line '
               f"(a fragment is accepted if it has {MIN_FRAGMENT} or more characters, or half the line)")
        return
    near = [i + 1 for i in range(max(0, a - 15), min(len(lines), b + 15)) if q and q == norm_line(lines[i])]
    where = f"; it is on line {near[0]}" if near else "; not found within 15 lines"
    c.fail(f'quote is not on {path}:{a}: "{quote[:60]}"{where}')


def check_hashes(c, text):
    # Hashes inside quoted code are data, not citations: scan prose, bare-hash spans and git commands only.
    keep = lambda m: m.group(0) if re.match(r"[0-9a-f]{7,40}\b", m.group(1)) or m.group(1).startswith("git ") else " "
    scannable = re.sub(r"`([^`\n]*)`", keep, text)
    for h in sorted(set(hashes_in(scannable, c.commit_exists))):
        if not c.commit_exists(h):
            c.fail(f"no such commit: {h}. Was it copied from somewhere other than this repository's history?")
        elif h[:7] in c.in_range:
            c.warn(f"{h} is inside the audited range; it cannot be History or volatility evidence")


def check_measured(c, i, vol, end_files, finding=True):
    segs = list(MEASURED.finditer(vol))
    if not segs:
        if finding:
            c.fail(f"{i}: write measured volatility as volatility.py's 'report as' line: "
                   "'measured: N days (hashes) over `path:start-end`', one per end")
        for s in SHORT_MEASURED.finditer(vol):
            n, hashes = int(s.group(1)), hashes_in(s.group(2), c.commit_exists)
            for h in hashes:
                if not c.commit_exists(h):
                    c.fail(f"{i}: no such commit: {h}")
            days = {c.commit_day(h) for h in hashes if c.commit_exists(h)}
            if len(days) < n:
                c.fail(f"{i}: claims {n} days, but the listed commits fall on {len(days)} distinct days")
        return
    best = 0
    for s in segs:
        n, listed, path, a, b = int(s.group(1)), s.group(2) or "", s.group(3), int(s.group(4)), int(s.group(5))
        hashes = hashes_in(listed, c.commit_exists)
        best = max(best, n)
        if end_files and not any(path == e or path.startswith(e.rstrip("/") + "/") for e in end_files):
            c.fail(f"{i}: volatility measured over {path}, which is not one of the ends")
        for h in hashes:
            if not c.commit_exists(h):
                c.fail(f"{i}: no such commit: {h}")
        days = {c.commit_day(h) for h in hashes if c.commit_exists(h)}
        if len(days) < n:
            c.fail(f"{i}: claims {n} days over {path}, but the listed commits fall on {len(days)} distinct days")
        history = c.line_history(path, a, b)
        if history is None:
            c.warn(f"{i}: partial clone, so the commits over {path}:{a}-{b} were not checked (--allow-fetch)")
            continue
        for h in hashes:
            if h[:7] in c.in_range:
                c.fail(f"{i}: volatility commit {h} is inside the audited range")
            elif history and h[:7] == history[-1]:
                c.fail(f"{i}: volatility commit {h} created {path}:{a}-{b}; creation is not a change")
            elif h[:7] not in history:
                c.fail(f"{i}: volatility commit {h} did not change {path}:{a}-{b}")
    if finding and best < HIGH_DAYS:
        c.fail(f"{i}: measured at most {best} day(s); a Finding needs {HIGH_DAYS} or more at one end "
               "(fewer is a Question or Tolerated)")


def check_finding(c, i, body):
    words = len(body.split())
    if words >= FINDING_WORDS:
        c.fail(f"finding {i}: {words} words; the cap is under {FINDING_WORDS}")
    field = lambda name: (re.search(rf"^- {name}:?[ \t]*(.*)$", body, re.M | re.I) or [None, None])[1]
    ends, module = field("Ends"), field("Module")
    end_files, end_lines = [], []
    if ends is not None:
        found = [m for m in re.finditer(r"`([^`\s:]+):(\d+)(?:-(\d+))?`[ \t]*`([^`\n]+)`", ends) if c.is_path(m.group(1))]
        end_lines = [(m.group(1), int(m.group(2))) for m in found]
        for m in found:
            lines = c.lines(m.group(1))
            a, b = int(m.group(2)), int(m.group(3) or m.group(2))
            if lines and 1 <= a <= b <= len(lines) and IDENTIFIER.fullmatch(norm_line(m.group(4))):
                check_quote(c, m.group(1), a, b, m.group(4), lines, strict=True)
        pairs = [p for p, _ in end_lines]
        if len(pairs) < 2:
            c.fail(f"finding {i}: Ends needs two `path:line` `exact text` pairs")
        elif len(set(pairs)) < 2:
            c.fail(f"finding {i}: both ends are in {pairs[0]}: one file is low distance, so the pair is balanced "
                   "(a junk drawer uses the Module form)")
        end_files = sorted(set(pairs))
    elif module is not None:
        end_files = [p for p in re.findall(r"`([^`\s:]+)`", module) if c.is_path(p)]
    else:
        c.fail(f"finding {i}: needs an Ends line (or Module, for a junk drawer)")

    vol = field("Volatility")
    if vol is None:
        c.fail(f"finding {i}: no Volatility line")
    elif vol.startswith("measured:"):
        check_measured(c, f"finding {i}", vol, end_files)
    elif vol.startswith("user:"):
        if not re.search(r"[\"“].+[\"”]", vol):
            c.fail(f"finding {i}: user volatility needs the user's words in quotes")
    elif vol.startswith("docs:"):
        paths = [p for p in re.findall(r"`?([\w./-]+\.\w+)`?", vol) if c.is_path(p)]
        if not any(os.path.exists(os.path.join(c.repo, p)) for p in paths):
            c.fail(f"finding {i}: docs volatility needs a document path that exists")
    else:
        c.fail(f"finding {i}: Volatility must start with user:, docs: or measured: (unknown makes it a Question)")

    hist = field("History")
    if hist is None:
        c.fail(f"finding {i}: no History line")
    elif hist.startswith("user:"):
        if not re.search(r"[\"“].+[\"”]", hist):
            c.fail(f"finding {i}: History from the user needs their words in quotes")
    else:
        hashes = hashes_in(hist, c.commit_exists)
        if not hashes:
            c.fail(f"finding {i}: History needs a commit that changed both ends, or 'user: \"their words\"'"
                   " (a hypothetical change makes it a Question)")
        for h in hashes:
            if not c.commit_exists(h):
                c.fail(f"finding {i}: no such commit: {h}. Was it copied from somewhere other than this repository's history?")
                continue
            for path, line in end_lines:
                if c.created(h, path, line):
                    c.fail(f"finding {i}: History commit {h} created {path}:{line}; creating both ends is not a change to them")
                    break
            if h[:7] in c.in_range:
                c.fail(f"finding {i}: History commit {h} is inside the audited range; it cannot vouch for itself")
            if len(end_files) >= 2 and ends is not None:
                missing = [f for f in end_files if f not in c.touched(h)]
                if missing:
                    c.fail(f"finding {i}: History commit {h} does not touch {', '.join(missing)}")

    fix = re.search(r"^- Fix \(rung (\d)\):(.*)$", body, re.M)
    if not fix:
        c.fail(f"finding {i}: needs '- Fix (rung N): ...'")
    else:
        rung = int(fix.group(1))
        if not 1 <= rung <= TOP_RUNG:
            c.fail(f"finding {i}: rung {rung} does not exist (1-{TOP_RUNG})")
        if rung < TOP_RUNG:
            for p in re.findall(r"`([^`\s:]+)(?::\d+(?:-\d+)?)?`", fix.group(2)):
                if "/" in p and not os.path.exists(os.path.join(c.repo, p)):
                    c.fail(f"finding {i}: the fix names {p}, a path that does not exist; "
                           f"only rung {TOP_RUNG} may add something new")

    check = field("Check")
    if check is None or "`" not in check:
        c.fail(f"finding {i}: needs '- Check: `command`'")


def check_report(c, text):
    first = next((l for l in text.splitlines() if l.strip()), "")
    if not first.startswith("# Coupling audit:"):
        c.fail("the first line must be '# Coupling audit: SCOPE'")
    if not re.search(r"^History:.*Verified by:", text, re.M):
        c.fail("the header needs 'History: ... · Verified by: ...'")
    secs = sections(text)
    for name in secs:
        if name not in SECTIONS:
            c.fail(f"unknown section '## {name}'; the sections are: {', '.join(SECTIONS)}")
    for name, body in secs.items():
        if not body.strip():
            c.fail(f"section '## {name}' is empty; leave empty sections out")
    if not any(b.strip() for b in secs.values()) and NO_EVIDENCE not in text:
        c.fail(f"no sections: the report must then say '{NO_EVIDENCE}'")

    check_citations(c, text)
    check_hashes(c, text)

    body = secs.get("Findings", "")
    findings = re.split(r"^### \d+\.", body, flags=re.M)
    if findings[0].strip():
        c.fail("each finding must start with a '### N. ' heading (### 1., ### 2., ...); "
               "text outside those headings is not checked")
    findings = findings[1:]
    if len(findings) > MAX_FINDINGS:
        c.fail(f"{len(findings)} findings; the cap is {MAX_FINDINGS}. Rank them; list the rest in one Not checked entry")
    for i, f in enumerate(findings, 1):
        check_finding(c, i, f)

    for name, sbody in secs.items():
        if name == "Findings":
            continue
        entries = re.split(r"^(?:- |\d+\. )", sbody, flags=re.M)[1:]
        for j, e in enumerate(entries, 1):
            if "measured:" in e:
                check_measured(c, f"'{name}' entry {j}", e, [], finding=False)
        if len(entries) > MAX_ENTRIES:
            c.fail(f"'{name}': {len(entries)} entries; the cap is {MAX_ENTRIES}")
        for j, e in enumerate(entries, 1):
            if len(e.split()) >= ENTRY_WORDS:
                c.fail(f"'{name}' entry {j}: {len(e.split())} words; the cap is under {ENTRY_WORDS}")

    total = len(text.split())
    if total >= TOTAL_WORDS:
        c.fail(f"the report is {total} words; the cap is under {TOTAL_WORDS}")
    for cmd in re.findall(r"`(git [^`]+)`", text):
        if "gc.auto=0" not in cmd:
            c.warn(f"git command without -c gc.auto=0: `{cmd[:60]}`")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("report", help="the draft report, saved outside the repository")
    p.add_argument("--range", dest="audited", default="", metavar="A..B", help="the audited git range, if any")
    p.add_argument("--allow-fetch", action="store_true", help="in a partial clone, permit the line-history check")
    p.add_argument("--repo", default=".", help="repository root (default: current directory)")
    a = p.parse_args(argv)
    probe = subprocess.run(["git", "-C", a.repo, "-c", "gc.auto=0", "rev-parse", "--git-dir"], capture_output=True)
    if probe.returncode:
        print(f"FAIL {a.repo} is not a git repository; run from the repository root or pass --repo")
        sys.exit(2)
    c = Checker(a.repo, a.allow_fetch, a.audited)
    with open(a.report, errors="replace") as f:
        check_report(c, f.read())
    for w in c.warns:
        print("WARN " + w)
    for f in c.fails:
        print("FAIL " + f)
    print(f"{'FAILED' if c.fails else 'OK'}: {len(c.fails)} failures, {len(c.warns)} warnings")
    sys.exit(1 if c.fails else 0)


if __name__ == "__main__":
    main()
