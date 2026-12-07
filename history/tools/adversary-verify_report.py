"""Check a coupling-audit report against the repository. Run from the repo root:
python3 verify_report.py REPORT.md   -> prints FAIL lines, exits 1 if any."""
import re, subprocess, sys, os
text = open(sys.argv[1]).read(); fails = []
def fail(msg): fails.append(msg)
norm = lambda s: re.sub(r"\s+", " ", s).strip()
# 1. every `path:line` must exist; every `path:line` `quote` must match within 3 lines
for m in re.finditer(r'`([\w./-]+):(\d+)(?:-(\d+))?`(?:\s*`([^`]+)`)?', text):
    path, a, b, quote = m.group(1), int(m.group(2)), int(m.group(3) or m.group(2)), m.group(4)
    if not os.path.isfile(path): fail(f"no such file: {path}"); continue
    lines = open(path, errors="replace").read().splitlines()
    if b > len(lines): fail(f"{path} has {len(lines)} lines, cited {b}"); continue
    if quote and norm(quote) not in norm(" ".join(lines[max(a-4, 0):b+3])):
        fail(f'quote not found near {path}:{a}: "{quote}"')
# 2. per-finding checks
sec = lambda name: (re.search(rf"^## {name}.*?(?=^## |\Z)", text, re.S | re.M) or [""])[0]
findings = re.split(r"^### \d+\.", sec("Findings"), flags=re.M)[1:]
if len(findings) > 5: fail(f"{len(findings)} findings; the cap is 5")
for i, f in enumerate(findings, 1):
    if len(f.split()) > 200: fail(f"finding {i}: {len(f.split())} words; the cap is 200")
    ends = re.search(r"^- Ends:(.*)$", f, re.M)
    if not ends or len(re.findall(r'`[\w./-]+:\d+`\s*`', ends.group(1))) < 2:
        fail(f"finding {i}: Ends needs two `path:line` `quote` pairs")
    vol = re.search(r"^- Volatility:\s*(.*)$", f, re.M)
    v = vol.group(1) if vol else ""
    if not re.match(r"(measured:|user:)", v): fail(f"finding {i}: Volatility must be 'measured: <hashes>' or 'user: \"...\"'")
    for h in re.findall(r"\b[0-9a-f]{7,40}\b", v):
        if subprocess.run(["git", "cat-file", "-e", h + "^{commit}"], capture_output=True).returncode:
            fail(f"finding {i}: no such commit {h}"); continue
        touched = subprocess.run(["git", "show", "--name-only", "--format=", h], capture_output=True, text=True).stdout.split()
        end_files = re.findall(r"`([\w./-]+):\d+`", ends.group(1)) if ends else []
        if not any(e in touched for e in end_files):
            fail(f"finding {i}: commit {h} touches neither end")
    if v.startswith("measured:") and len(re.findall(r"\b[0-9a-f]{7,40}\b", v)) < 2:
        fail(f"finding {i}: measured volatility needs at least 2 commit hashes")
    fix = re.search(r"^- Smallest fix:(.*)$", f, re.M)
    if fix and "rung 7" not in fix.group(1):
        for p in re.findall(r"`([\w./-]+\.\w+)(?:::\w+)?`", fix.group(1)):
            if not os.path.exists(p): fail(f"finding {i}: fix names new path {p} but is not marked rung 7")
# 3. size of the other sections
for name, cap in (("Tolerated", 5), ("Questions", 3)):
    n = len(re.findall(r"^- ", sec(name), re.M))
    if n > cap: fail(f"{name}: {n} entries; the cap is {cap}")
if len(text.split()) > 900: fail(f"report is {len(text.split())} words; the cap is 900")
print("\n".join("FAIL " + x for x in fails) or "OK"); sys.exit(1 if fails else 0)
