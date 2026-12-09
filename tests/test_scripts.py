"""Tests for the coupling-audit scripts, run against the fixture repository.

    python3 -m unittest discover -s tests -v
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixture  # noqa: E402

SCRIPTS = os.path.join(HERE, "..", "skills", "coupling-audit", "scripts")
sys.path.insert(0, SCRIPTS)
import check_report  # noqa: E402

REPO = None
_tmp = None


def setUpModule():
    global REPO, _tmp
    _tmp = tempfile.TemporaryDirectory()
    REPO = fixture.build(_tmp.name)


def tearDownModule():
    _tmp.cleanup()


def run(script, *args, cwd=None):
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], cwd=cwd or REPO.root,
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def h(key, n=7):
    return REPO.hashes[key][:n]


def git_snapshot(root):
    """Names and sizes of everything under .git/objects and .git/refs: a repack or fetch changes it.
    (git status may rewrite .git/index, so a clean status alone cannot show that .git was left alone.)"""
    out = []
    for sub in ("objects", "refs"):
        for dirpath, _, files in os.walk(os.path.join(root, ".git", sub)):
            out += [(os.path.relpath(os.path.join(dirpath, f), root), os.path.getsize(os.path.join(dirpath, f)))
                    for f in files]
    return sorted(out)


class CochangeTest(unittest.TestCase):
    def test_cross_pair_found(self):
        code, out = run("cochange.py", "--scope", "src/app", "--modules", "src/app/billing", "src/app/orders")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"5\s+5d\s+100% CROSS\s+src/app/billing/rules.py  <->  src/app/orders/service.py")
        self.assertIn("1 skipped for touching >30 files", out)
        self.assertNotIn("THIN HISTORY", out)

    def test_without_modules_pairs_are_dir(self):
        code, out = run("cochange.py")
        self.assertIn(" DIR ", out)

    def test_thin_window(self):
        code, out = run("cochange.py", "--since", "2.months")
        self.assertIn("THIN HISTORY", out)

    def test_bad_revision_fails_loudly(self):
        code, out = run("cochange.py", "--rev", "no-such-branch")
        self.assertEqual(code, 2)
        self.assertIn("GIT FAILED", out)

    def test_empty_window(self):
        code, out = run("cochange.py", "--since", "1.minute")
        self.assertEqual(code, 2)
        self.assertIn("NO COMMITS", out)

    def test_mistyped_scope_warns(self):
        code, out = run("cochange.py", "--scope", "src/ap")
        self.assertIn("WARNING: src/ap does not exist", out)

    def test_range_mode_excludes_the_range(self):
        code, out = run("cochange.py", "--rev", h("co100"), "--modules", "src/app/billing", "src/app/orders")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"4\s+4d\s+100% CROSS")  # create, co200, co150, co100; nothing after the base

    def test_reads_only(self):
        before = git_snapshot(REPO.root)
        run("cochange.py")
        run("cochange.py", "--pair", fixture.RULES, fixture.SERVICE)
        run("volatility.py", fixture.RULES, "--lines", "40,62")
        run("copies.py")
        self.assertEqual(git_snapshot(REPO.root), before)

    def test_manifests_are_noise_and_deleted_files_marked(self):
        code, out = run("cochange.py", "--modules", "src/app/billing", "src/app/orders")
        self.assertNotIn("pyproject.toml", out)
        self.assertIn(f"{fixture.LEDGER_OLD} (gone)", out)

    def test_files_outside_the_modules_are_tagged_outside(self):
        code, out = run("cochange.py", "--modules", "src/app/billing")
        self.assertRegex(out, r"outside\s+src/app/billing/rules.py  <->  src/app/orders/service.py")

    def test_pair_lists_shared_commits(self):
        code, out = run("cochange.py", "--pair", fixture.RULES, fixture.SERVICE)
        self.assertEqual(code, 0, out)
        self.assertIn("changed both", out)
        self.assertIn(": 5, on 5 distinct days", out)  # the creation commit and the four window changes
        for key in ("create", "co200", "co150", "co100", "co50"):
            self.assertIn(h(key), out)
        self.assertNotIn(h("sweep"), out)

    def test_pair_marks_the_creating_commit(self):
        code, out = run("cochange.py", "--pair", fixture.RULES, fixture.SERVICE)
        self.assertRegex(out, rf"{h('create')}.*<- created .*: not a change")

    def test_shallow_clone_warns(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "clone", "-q", "--depth", "5", "file://" + REPO.root, d], check=True, capture_output=True)
            code, out = run("cochange.py", cwd=d)
            self.assertIn("SHALLOW CLONE", out)


class VolatilityTest(unittest.TestCase):
    def test_counts_days_not_commits_and_skips_creation(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40,62")
        self.assertEqual(code, 0, out)
        self.assertIn("counted: 6 commits on 5 distinct days", out)
        self.assertIn("rating: HIGH", out)
        self.assertRegex(out, rf"{h('create')} 'Initial import' not counted: created these lines")

    def test_marks_sweeps_for_review_but_counts_them(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40,62")
        self.assertRegex(out, rf"{h('sweep')} 'Format with black' counted  <- review \(touches 36 files")

    def test_exclude(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40,62",
                        "--exclude", f"{h('sweep')},{h('sameday')},{h('co100')}")
        self.assertIn("counted: 3 commits on 3 distinct days", out)
        self.assertIn(f"report as: measured: 3 days ({h('co50')}, {h('co150')}, {h('co200')}) over `{fixture.RULES}:40-62`", out)

    def test_one_or_two_days_is_unknown(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40,62", "--since", "60.days")
        self.assertIn("rating: UNKNOWN (1-2 days", out)

    def test_untouched_lines_are_low(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "1,5")
        self.assertIn("rating: LOW", out)
        self.assertIn("report as: measured: 0 days in 12.months", out)

    def test_thin_window_is_unknown_not_low(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "1,5", "--since", "30.days")
        self.assertIn("rating: UNKNOWN (0 days, but the history is thin", out)

    def test_thin_means_the_same_in_both_scripts(self):
        import cochange
        import volatility
        self.assertIs(volatility.is_thin, cochange.is_thin)
        for extra in (["--since", "30.days"], ["--since", "12.months"], ["--ignore", "^src/app/util/"]):
            _, co = run("cochange.py", *extra)
            _, vo = run("volatility.py", fixture.RULES, "--lines", "1,5", *extra)
            self.assertEqual("THIN HISTORY" in co, "history is thin" in vo, extra)
        self.assertIn("THIN HISTORY", run("cochange.py", "--ignore", "^src/app/util/")[1])

    def test_shallow_clone_refused(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "clone", "-q", "--depth", "5", "file://" + REPO.root, d], check=True, capture_output=True)
            code, out = run("volatility.py", fixture.RULES, "--lines", "40,62", cwd=d)
            self.assertEqual(code, 2)
            self.assertIn("SHALLOW CLONE", out)

    def test_moved_code_is_not_rated_low(self):
        code, out = run("volatility.py", fixture.LEDGER, "--lines", "1,12")
        self.assertIn("MOVED?", out)
        self.assertIn("rating: UNKNOWN (the lines may have moved here", out)

    def test_range_commits_are_not_counted(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40,62", "--range", f"{h('co100')}..HEAD")
        self.assertIn(f"{h('co50')} 'Change refund window to 30 days' not counted: inside the audited range", out)
        self.assertIn("counted: 4 commits on 4 distinct days", out)

    def test_report_as_names_exclusions(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40,62", "--exclude", h("sweep"))
        self.assertRegex(out, rf"over `{fixture.RULES}:40-62` excluding {h('sweep')}")

    def test_unknown_exclude_warns(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40,62", "--exclude", "abc1234")
        self.assertIn("WARNING: --exclude names commits not in this list: abc1234", out)

    def test_bad_line_spec(self):
        code, out = run("volatility.py", fixture.RULES, "--lines", "40-62")
        self.assertEqual(code, 2)

    def test_partial_clone_refuses_without_allow_fetch(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "clone", "-q", "--no-local", REPO.root, d], check=True, capture_output=True)
            subprocess.run(["git", "-C", d, "config", "remote.origin.promisor", "true"], check=True)
            code, out = run("volatility.py", fixture.RULES, "--lines", "40,62", cwd=d)
            self.assertEqual(code, 2)
            self.assertIn("PARTIAL CLONE", out)
            code, out = run("volatility.py", fixture.RULES, "--lines", "40,62", "--allow-fetch", cwd=d)
            self.assertEqual(code, 0, out)


class CopiesTest(unittest.TestCase):
    def test_missing_scope_warns(self):
        code, out = run("copies.py", "--scope", "src/ap")
        self.assertIn("WARNING: src/ap does not exist", out)

    def test_lists_names_defined_in_two_files(self):
        code, out = run("copies.py", "--scope", "src/app")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, rf"2 settle: {fixture.RULES}:40  {fixture.REFUNDS}:1")
        self.assertNotIn(" main:", out)   # a common name
        self.assertNotIn(" post:", out)   # defined once
        self.assertNotIn("test_settle", out)  # tests are skipped


def good_report():
    return f"""# Coupling audit: src/app
History: 57 commits: 56 used, on 55 distinct days · Verified by: fresh subagent

## Findings
### 1. The refund window: billing ↔ orders
- Ends: `{fixture.RULES}:41` `refund_window = 30` · `{fixture.SERVICE}:10` `return order.status == "paid" and order.age <= 30`
- Strength / distance: functional / medium, because billing and orders are separate packages
- Volatility: measured: 4 days ({h('co50')}, {h('co100')}, {h('co150')}, {h('co200')}) over `{fixture.RULES}:40-62`
- History: {h('co200')} "Change refund window to 14 days"
- If one end is missed: nothing fails until a refund is refused
- Fix (rung 2): service.py calls billing's window; deletes `{fixture.SERVICE}:10-10`; tests touched: `{fixture.TEST}`
- Check: `git -c gc.auto=0 log --format='%h %s' -- {fixture.RULES} {fixture.SERVICE}`

## Tolerated
- Rules header: `{fixture.RULES}:1` `# rules header line 1`, unchanged since {h('create')}.
"""


class CheckReportTest(unittest.TestCase):
    def check(self, text):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(text)
        try:
            return run("check_report.py", f.name)
        finally:
            os.unlink(f.name)

    def assertFails(self, text, fragment):
        code, out = self.check(text)
        self.assertEqual(code, 1, out)
        self.assertIn(fragment, out)

    def test_good_report_passes(self):
        code, out = self.check(good_report())
        self.assertEqual(code, 0, out)
        self.assertIn("OK: 0 failures, 0 warnings", out)

    def test_hash_from_the_environment(self):
        # the v1 dry run cited the session directory's prefix as a commit
        self.assertFails(good_report().replace(h("co200"), "49eeccce", 1), "no such commit: 49eeccce")

    def test_hash_of_only_digits_or_letters(self):
        # The fixture's hashes change daily, and on some days a cited one is all digits: test the rule directly.
        commits = {"2726221", "deadbee"}
        found = check_report.hashes_in("2726221 deadbee abc1234 1234567 defaced", commits.__contains__)
        self.assertEqual(found, ["2726221", "deadbee", "abc1234"])

    def test_quote_on_the_wrong_line(self):
        self.assertFails(good_report().replace(f"{fixture.RULES}:41`", f"{fixture.RULES}:44`"),
                         "it is on line 41")

    def test_missing_file(self):
        self.assertFails(good_report().replace(fixture.SERVICE + ":10`", "orders/service.py:10`", 1),
                         "path does not exist: orders/service.py")

    def test_volatility_below_high(self):
        self.assertFails(good_report().replace("measured: 4 days", "measured: 2 days"), "a Finding needs 3 or more")

    def test_days_claimed_exceed_commits(self):
        text = good_report().replace(f"({h('co50')}, {h('co100')}, {h('co150')}, {h('co200')})",
                                     f"({h('co50')}, {h('sameday')}, {h('co150')})")
        self.assertFails(text, "but the listed commits fall on 2 distinct days")

    def test_unlabelled_volatility(self):
        text = good_report().replace("Volatility: measured:", "Volatility: probably high, measured:")
        self.assertFails(text, "Volatility must start with user:, docs: or measured:")

    def test_history_must_touch_both_ends(self):
        self.assertFails(good_report().replace(f"History: {h('co200')}", f"History: {h('sweep')}"),
                         f"History commit {h('sweep')} does not touch {fixture.SERVICE}")

    def test_hypothetical_history_is_not_a_finding(self):
        text = good_report().replace(f'History: {h("co200")} "Change refund window to 14 days"',
                                     "History: hypothetical: a new refund policy")
        self.assertFails(text, "History needs a commit")

    def test_new_path_below_rung_7(self):
        text = good_report().replace("Fix (rung 2): service.py calls billing's window;",
                                     "Fix (rung 3): add `src/app/shared/policy.py`;")
        self.assertFails(text, "only rung 7 may add something new")

    def test_caps(self):
        text = good_report().replace("## Tolerated\n", "## Tolerated\n" + "- filler entry\n" * 5)
        self.assertFails(text, "'Tolerated': 6 entries; the cap is 4")
        long = good_report() + "\n## Not checked\n" + "\n".join(f"- area {i}: " + "word " * 30 for i in range(4))
        long = long + "\n" + "padding " * 800
        self.assertFails(long, "the cap is under 900")

    def test_unknown_and_empty_sections(self):
        self.assertFails(good_report() + "\n## Notes\n- x\n", "unknown section '## Notes'")
        self.assertFails(good_report() + "\n## Dropped\n", "section '## Dropped' is empty")

    def test_no_candidates(self):
        text = "# Coupling audit: src/app\nHistory: 57 commits · Verified by: author only\n\nNo candidate passed the evidence rules.\n"
        code, out = self.check(text)
        self.assertEqual(code, 0, out)

    def test_findings_without_numbered_headings_fail(self):
        self.assertFails(good_report().replace("### 1. The refund window", "### Finding 1: The refund window"),
                         "each finding must start with a '### N. ' heading")

    def test_history_hypothetical_mentioning_user_fails(self):
        text = good_report().replace(f'History: {h("co200")} "Change refund window to 14 days"',
                                     "History: hypothetical: a user-facing change")
        self.assertFails(text, "History needs a commit")

    def test_history_from_the_user_passes(self):
        text = good_report().replace(f'History: {h("co200")} "Change refund window to 14 days"',
                                     'History: user: "we change the refund window every quarter, in both places"')
        code, out = self.check(text)
        self.assertEqual(code, 0, out)

    def test_both_ends_in_one_file_fail(self):
        text = good_report().replace(f"`{fixture.SERVICE}:10` `return order.status == \"paid\" and order.age <= 30`",
                                     f"`{fixture.RULES}:62` `return refund_window`")
        self.assertFails(text, "both ends are in")

    def test_short_fragment_quote_fails(self):
        self.assertFails(good_report().replace("`refund_window = 30`", "`30`"), "short fragment")

    def test_an_identifier_after_a_citation_is_a_pointer_outside_ends(self):
        code, out = self.check(good_report() + f"\n## Not checked\n- `{fixture.RULES}:41` `refund_window` elsewhere.\n")
        self.assertEqual(code, 0, out)
        self.assertFails(good_report() + f"\n## Not checked\n- `{fixture.RULES}:41` `settle_window` elsewhere.\n",
                         "quote is not on")
        # in a finding's Ends the same pointer is not enough: the end must be quoted as a line
        text = good_report().replace('`return order.status == "paid" and order.age <= 30`', "`order.status`")
        self.assertFails(text, "short fragment")

    def test_missing_source_file_fails_even_without_a_slash(self):
        self.assertFails(good_report() + "\n## Not checked\n- `app.py:12` `x = 1`\n", "path does not exist: app.py")

    def test_unusual_path_characters_are_checked(self):
        self.assertFails(good_report() + "\n## Not checked\n- `app/[id]/page.tsx:2` `fake`\n",
                         "path does not exist: app/[id]/page.tsx")

    def test_no_false_alarms_on_identifiers_ports_and_hex_in_code(self):
        text = good_report().replace("Fix (rung 2): service.py calls billing's window;",
                                     "Fix (rung 2): service.py calls `billing.rules.refund_window`;")
        text += "\n## Not checked\n- The cache at `redis:6379`, keyed by `token = \"a1b2c3d4e5f6\"`.\n"
        code, out = self.check(text)
        self.assertEqual(code, 0, out)

    def test_creation_commit_is_not_volatility(self):
        text = good_report().replace(f"measured: 4 days ({h('co50')}, {h('co100')}, {h('co150')}, {h('co200')})",
                                     f"measured: 3 days ({h('create')}, {h('co150')}, {h('co200')})")
        self.assertFails(text, f"volatility commit {h('create')} created")

    def test_volatility_commit_must_change_the_lines(self):
        text = good_report().replace(f"({h('co50')}, {h('co100')}, {h('co150')}, {h('co200')})",
                                     f"({h('co50')}, {h('co100')}, {h('co150')}, {h('filler45')})")
        self.assertFails(text, f"volatility commit {h('filler45')} did not change")

    def test_measured_needs_the_report_as_form(self):
        text = good_report().replace(f" over `{fixture.RULES}:40-62`", "")
        self.assertFails(text, "write measured volatility as volatility.py's 'report as' line")

    def test_measured_claims_outside_findings_are_counted(self):
        text = good_report() + f"\n## Questions for you\n- Will the fee change? measured: 3 days ({h('co200')}).\n"
        self.assertFails(text, "claims 3 days, but the listed commits fall on 1 distinct days")

    def test_range_evidence_cannot_vouch_for_itself(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(good_report())
        try:
            code, out = run("check_report.py", f.name, "--range", f"{h('co100')}..HEAD")
        finally:
            os.unlink(f.name)
        self.assertEqual(code, 1, out)
        self.assertIn(f"volatility commit {h('co50')} is inside the audited range", out)

    def test_fake_hash_inside_a_code_span_fails(self):
        text = good_report().replace(f'History: {h("co200")} "Change refund window to 14 days"',
                                     "History: `deadbee1 Change refund window to 14 days`")
        self.assertFails(text, "no such commit: deadbee1")

    def test_creation_commit_is_not_history(self):
        text = good_report().replace(f'History: {h("co200")}', f'History: {h("create")}')
        self.assertFails(text, f"History commit {h('create')} created")

    def test_extensionless_files_can_be_cited(self):
        code, out = self.check(good_report() + "\n## Not checked\n- The port in `Dockerfile:2` `EXPOSE 8000`.\n")
        self.assertEqual(code, 0, out)
        self.assertFails(good_report() + "\n## Not checked\n- `Dockerfile:2` `EXPOSE 9000`\n", "quote is not on Dockerfile:2")

    def test_host_and_port_only_warn(self):
        code, out = self.check(good_report() + "\n## Not checked\n- The database at `db.internal:5432`.\n")
        self.assertEqual(code, 0, out)
        self.assertIn("WARN not checked: `db.internal:5432`", out)

    def test_junk_drawer_measured_under_its_module(self):
        text = good_report().replace(
            f"- Ends: `{fixture.RULES}:41` `refund_window = 30` · `{fixture.SERVICE}:10` "
            f"`return order.status == \"paid\" and order.age <= 30`",
            "- Module: `src/app/billing` · Groups: rules: orders; ledger_cfg: none")
        code, out = self.check(text)
        self.assertEqual(code, 0, out)

    def test_docs_and_user_volatility(self):
        vol = f"measured: 4 days ({h('co50')}, {h('co100')}, {h('co150')}, {h('co200')}) over `{fixture.RULES}:40-62`"
        code, out = self.check(good_report().replace(vol, "docs: `README.md` says the window changes quarterly"))
        self.assertEqual(code, 0, out)
        self.assertFails(good_report().replace(vol, "docs: `docs/roadmap.md`"), "docs volatility needs a document path")
        self.assertFails(good_report().replace(vol, "user: changes often"), "user volatility needs the user's words")

    def test_range_end_must_be_checked_out(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(good_report())
        try:
            code, out = run("check_report.py", f.name, "--range", f"{h('co200')}..{h('co100')}")
        finally:
            os.unlink(f.name)
        self.assertIn(f"{h('co100')} is not checked out", out)

    def test_git_without_gc_guard_warns(self):
        code, out = self.check(good_report().replace("git -c gc.auto=0 log", "git log"))
        self.assertIn("WARN git command without -c gc.auto=0", out)


if __name__ == "__main__":
    unittest.main()
