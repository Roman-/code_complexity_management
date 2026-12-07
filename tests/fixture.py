"""Build a small git repository with a known history, for the script tests.

Layout (the paths match the example values in SKILL.md, so its commands run here):
  src/app/billing/rules.py   lines 40-62 hold settle(), whose refund window
                             src/app/orders/service.py:10 repeats
  src/app/orders/service.py
  src/app/util/helpers.py    filler commits, one per day, so the history is not thin
  src/app/gen/*.py           touched by one 36-file sweep
  tests/test_billing.py

History, in days before today:
  300  create everything                                  (creates rules.py 40-62)
  200, 150, 100, 50  change the window in rules.py and service.py together
  120  "Format with black": 36 files, one comment line inside settle()
  50   a second commit the same day: "Tweak settle comment"
  250, 220, 180  change src/app/billing/ledger.py and ledger_cfg.py together
  30   "Move ledger into orders": post() moves into a new, larger src/app/orders/ledger.py
  plus 50 filler commits on other days that touch only helpers.py
pyproject.toml changes with the refund-window commits; it is noise, so it never pairs.
"""
import datetime
import os
import subprocess

RULES = "src/app/billing/rules.py"
SERVICE = "src/app/orders/service.py"
HELPERS = "src/app/util/helpers.py"
LEDGER_OLD = "src/app/billing/ledger.py"
LEDGER = "src/app/orders/ledger.py"
REFUNDS = "src/app/orders/refunds.py"  # a second settle(), to be found by copies.py
TEST = "tests/test_billing.py"


def rules(window, note="v1", comment="settle an order"):
    lines = [f"# rules header line {i}" for i in range(1, 40)]          # lines 1-39
    body = ["def settle(order):",                                        # 40
            f"    refund_window = {window}",                             # 41
            f"    # {comment}"]                                          # 42
    body += [f"    step_{i} = order.amount * {i}" for i in range(3, 13)]  # 43-52
    body += [f"    # formatting note {note}"]                            # 53
    body += [f"    check_{i} = step_{i % 10 + 3}" for i in range(1, 9)]   # 54-61
    body += ["    return refund_window"]                                 # 62
    tail = [f"# rules tail line {i}" for i in range(63, 71)]             # 63-70
    return "\n".join(lines + body + tail) + "\n"


def service(window):
    lines = [f"# service line {i}" for i in range(1, 9)]                 # 1-8
    lines += ["def can_refund(order):",                                  # 9
              f'    return order.status == "paid" and order.age <= {window}',  # 10
              "    # end"]                                               # 11
    return "\n".join(lines) + "\n"


def ledger(version):
    return "\n".join(["def post(entry):", f"    fee = {version}"] +
                     [f"    line_{i} = entry.amount + {i}" for i in range(3, 12)] + ["    return fee"]) + "\n"  # 12 lines


class Repo:
    def __init__(self, root):
        self.root = root
        self.hashes = {}
        self.today = datetime.datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)

    def git(self, *args, env=None):
        r = subprocess.run(["git", "-c", "gc.auto=0", *args], cwd=self.root, check=True,
                           capture_output=True, text=True, env=env)
        return r.stdout.strip()

    def commit(self, key, msg, days_ago, files, hour=12):
        for path, content in files.items():
            full = os.path.join(self.root, path)
            if content is None:
                os.remove(full)
                continue
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(content)
        when = (self.today - datetime.timedelta(days=days_ago)).replace(hour=hour).isoformat()
        env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        self.git("add", "-A")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-q", "-m", msg, env=env)
        self.hashes[key] = self.git("rev-parse", "--short=8", "HEAD")


def build(root):
    """Create the fixture repository in an empty directory and return a Repo."""
    r = Repo(root)
    r.git("init", "-q")
    r.commit("create", "Initial import", 300, {
        RULES: rules(10), SERVICE: service(10), HELPERS: "x = 0\n",
        TEST: "def test_settle():\n    assert True\n", "README.md": "# app\n",
        "src/app/__init__.py": "", "src/app/billing/__init__.py": "", "src/app/orders/__init__.py": "",
        LEDGER_OLD: ledger(1), "src/app/billing/ledger_cfg.py": "FEE = 1\n", "pyproject.toml": "[project]\n",
        REFUNDS: "def settle(order):\n    return 7\n\ndef main():\n    pass\n",
        "src/app/orders/cli.py": "def main():\n    pass\n",
        "Dockerfile": "FROM python:3.12\nEXPOSE 8000\n",
    })
    windows = {200: 14, 150: 21, 100: 28, 50: 30}
    fillers = sorted(set(range(10, 296, 5)) - set(windows) - {120}, reverse=True)[:50]
    events = [(d, 12, "filler") for d in fillers] + [(d, 12, "co") for d in windows]
    events += [(120, 12, "sweep"), (50, 15, "sameday"), (30, 13, "move")]
    events += [(d, 13, "ledger") for d in (250, 220, 180)]
    window, note = 10, "v1"
    for days_ago, hour, kind in sorted(events, key=lambda e: (-e[0], e[1])):  # oldest first
        if kind == "filler":
            r.commit(f"filler{days_ago}", f"Helper tweak {days_ago}", days_ago, {HELPERS: f"x = {days_ago}\n"})
        elif kind == "co":
            window = windows[days_ago]
            r.commit(f"co{days_ago}", f"Change refund window to {window} days", days_ago,
                     {RULES: rules(window, note), SERVICE: service(window),
                      TEST: f"def test_settle():\n    assert {window}\n", "pyproject.toml": f"[project]\n# {window}\n"})
        elif kind == "ledger":
            r.commit(f"ledger{days_ago}", f"Ledger fee {days_ago}", days_ago,
                     {LEDGER_OLD: ledger(days_ago), "src/app/billing/ledger_cfg.py": f"FEE = {days_ago}\n"}, hour=hour)
        elif kind == "move":
            r.commit("move", "Move ledger into orders", days_ago,
                     {LEDGER_OLD: None, LEDGER: ledger(180) + "".join(f"# orders ledger note {i}\n" for i in range(40))},
                     hour=hour)  # extracted into a larger new file, so git sees no rename
        elif kind == "sweep":
            note = "v2"
            gen = {f"src/app/gen/mod{i}.py": f"# generated {i}\n" for i in range(35)}
            r.commit("sweep", "Format with black", days_ago, {RULES: rules(window, note), **gen})
        else:
            r.commit("sameday", "Tweak settle comment", days_ago,
                     {RULES: rules(window, note, comment="settle an order, then log it")}, hour=hour)
    r.final_window = 30
    return r
