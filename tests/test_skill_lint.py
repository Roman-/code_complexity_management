"""Lint the skill's text: the rules this project learned the hard way, checked mechanically.

Each test names the lesson it enforces (docs/lessons.md has the story).
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import fixture  # noqa: E402

SKILL_DIR = os.path.join(ROOT, "skills", "coupling-audit")
SKILL = os.path.join(SKILL_DIR, "SKILL.md")
REFS = sorted(glob.glob(os.path.join(SKILL_DIR, "reference", "*.md")))
SCRIPTS = sorted(glob.glob(os.path.join(SKILL_DIR, "scripts", "*.py")))
AGENTS = sorted(glob.glob(os.path.join(ROOT, "agents", "*.md")))
TEXTS = [SKILL] + REFS + AGENTS

# Word budgets. Raise one only on purpose: the skill grew one reasonable rule at a time before.
BUDGET = {"SKILL.md": 1400, "default": 900}

sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
import check_report  # noqa: E402
import volatility  # noqa: E402


def read(p):
    with open(p) as f:
        return f.read()


def code_segments(text):
    """Inline code spans and fenced-block lines, with the fence's language."""
    out = []
    for m in re.finditer(r"```(\w*)\n(.*?)```", text, re.S):
        out += [(m.group(1), line.strip()) for line in m.group(2).splitlines() if line.strip()]
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    out += [("inline", s) for s in re.findall(r"`([^`\n]+)`", prose)]
    return out


def bash_blocks(text):
    return [line.strip() for m in re.finditer(r"```bash\n(.*?)```", text, re.S)
            for line in m.group(1).splitlines() if line.strip()]


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return dict(re.findall(r"^(\w[\w-]*):\s*(.*)$", m.group(1), re.M)) if m else {}


class SkillTextLint(unittest.TestCase):
    def test_every_git_command_disables_auto_gc(self):
        # Lesson: the v2 text said "run git as git -c gc.auto=0" and then showed nine commands without it.
        for path in TEXTS:
            for lang, seg in code_segments(read(path)):
                if re.search(r"(^|[\s(;|&])git\s+[-a-z]", seg) and "gc.auto=0" not in seg:
                    self.fail(f"{os.path.relpath(path, ROOT)}: git without -c gc.auto=0: {seg}")

    def test_scripts_run_git_with_auto_gc_off(self):
        for path in SCRIPTS:
            for n, line in enumerate(read(path).splitlines(), 1):
                if '["git"' in line and "gc.auto=0" not in line:
                    self.fail(f"{os.path.basename(path)}:{n}: git call without gc.auto=0")

    def test_no_placeholders_in_runnable_code(self):
        # Lesson: `cochange <scope> 12.months` is shell redirection; it wrote a file into the audited repo.
        for path in TEXTS:
            for lang, seg in code_segments(read(path)):
                if lang == "markdown":
                    continue  # the report template, which is not run
                if re.search(r"<[A-Za-z][^>]*>", seg) and re.match(r"(python3|git|bash|sh)\b", seg):
                    self.fail(f"{os.path.relpath(path, ROOT)}: angle-bracket placeholder in a command: {seg}")

    def test_no_positional_dollar_arguments(self):
        # Lesson: Claude Code substitutes bare $1, $2 ... in skill text with the skill's arguments.
        for path in TEXTS:
            for m in re.finditer(r"\$\d|\$ARGUMENTS\[", read(path)):
                self.fail(f"{os.path.relpath(path, ROOT)}: positional {m.group(0)} would be substituted")

    def test_skill_dir_variable_only_in_skill_md(self):
        # ${CLAUDE_SKILL_DIR} is substituted in SKILL.md only; in a reference file it stays literal.
        for path in REFS:
            self.assertNotIn("${CLAUDE_SKILL_DIR}", read(path), os.path.relpath(path, ROOT))

    def test_paths_named_in_skill_md_exist(self):
        for rel in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", read(SKILL)):
            self.assertTrue(os.path.exists(os.path.join(SKILL_DIR, rel.rstrip("/"))), rel)

    def test_every_reference_is_reachable_from_skill_md(self):
        text = read(SKILL)
        for path in REFS + SCRIPTS:
            self.assertIn(os.path.basename(path), text, f"{os.path.basename(path)} is never named in SKILL.md")

    def test_agent_points_at_a_brief_that_exists(self):
        for path in AGENTS:
            for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", read(path)):
                self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), rel)

    def test_word_budgets(self):
        # Lesson: v1 2,270 words, v3 3,550; each addition was reasonable. A budget makes growth a decision.
        for path in [SKILL] + REFS:
            words = len(re.sub(r"```.*?```", "", read(path), flags=re.S).split())
            budget = BUDGET.get(os.path.basename(path), BUDGET["default"])
            self.assertLessEqual(words, budget, f"{os.path.relpath(path, ROOT)}: {words} words")

    def test_frontmatter(self):
        fm = frontmatter(read(SKILL))
        self.assertEqual(fm.get("name"), "coupling-audit")
        self.assertTrue(0 < len(fm.get("description", "")) <= 1024)
        for path in AGENTS:
            fm = frontmatter(read(path))
            self.assertEqual(fm.get("name"), os.path.basename(path)[:-3])
            self.assertNotIn("Edit", fm.get("tools", ""), "the verifier must not be able to edit")
            self.assertNotIn("Write", fm.get("tools", ""), "the verifier must not be able to write")


class OneSourceOfTruth(unittest.TestCase):
    """Lesson: the lite copy drifted (its rung 6 meant the opposite). Numbers that appear in
    several files are compared here, so a change in one place fails until all agree."""

    def test_report_caps(self):
        text = read(os.path.join(SKILL_DIR, "reference", "report.md"))
        c = check_report
        self.assertIn(f"at most {c.MAX_FINDINGS} findings, each under {c.FINDING_WORDS} words", text)
        self.assertIn(f"at most {c.MAX_ENTRIES} entries in each other section, each under {c.ENTRY_WORDS} words", text)
        self.assertIn(f"under {c.TOTAL_WORDS} words in total", text)
        self.assertIn(f"at most {c.MAX_FINDINGS} findings, and under {c.TOTAL_WORDS} words", read(SKILL))

    def test_sections(self):
        text = read(os.path.join(SKILL_DIR, "reference", "report.md"))
        template = re.search(r"```markdown\n(.*?)```", text, re.S).group(1)
        self.assertEqual(re.findall(r"^## (.+)$", template, re.M), check_report.SECTIONS)

    def test_verdicts(self):
        text = read(os.path.join(SKILL_DIR, "reference", "candidates.md"))
        verdicts = re.findall(r"^- \*\*(\w[\w ]*):\*\*", text.split("## Verdicts")[1], re.M)
        self.assertEqual(verdicts, ["Finding", "Already broken", "Question", "Tolerated", "Dropped"])
        self.assertIn(", ".join(verdicts[:-1]) + " or " + verdicts[-1], read(SKILL))

    def test_high_volatility_threshold(self):
        self.assertEqual(volatility.HIGH_DAYS, check_report.HIGH_DAYS)
        model = read(os.path.join(SKILL_DIR, "reference", "model.md"))
        self.assertIn(f"measured on {check_report.HIGH_DAYS} or more days", model)
        self.assertIn(f"1–{check_report.HIGH_DAYS - 1} days", model)

    def test_fix_ladder(self):
        text = read(os.path.join(SKILL_DIR, "reference", "fixes.md"))
        ladder = text.split("## The ladder")[1].split("\n## ")[0]
        rungs = re.findall(r"^(\d)\. ", ladder, re.M)
        self.assertEqual(rungs, [str(i) for i in range(1, check_report.TOP_RUNG + 1)])
        self.assertIn(f"rung {check_report.TOP_RUNG}", read(SKILL))
        self.assertIn("seven rungs", read(SKILL))


class CommandsInSkillMdRun(unittest.TestCase):
    """Lesson: I tested the function, never the line an agent would copy. Every command in
    SKILL.md's bash blocks runs here, as written, against the fixture repository."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(cls.tmp.name, "repo"))
        cls.repo = fixture.build(os.path.join(cls.tmp.name, "repo"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_commands(self):
        import test_scripts
        test_scripts.REPO = self.repo
        draft = os.path.join(self.tmp.name, "draft.md")
        with open(draft, "w") as f:
            f.write(test_scripts.good_report())
        lines = bash_blocks(read(SKILL))
        self.assertGreaterEqual(len(lines), 7)
        before = test_scripts.git_snapshot(self.repo.root)
        for line in lines:
            cmd = line.replace("${CLAUDE_SKILL_DIR}", SKILL_DIR)
            cmd = re.sub(r"(\S*/)?coupling-draft\.md", draft, cmd)
            r = subprocess.run(cmd, shell=True, cwd=self.repo.root, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{line}\n{r.stdout}{r.stderr}")
            self.assertNotIn("WARNING", r.stdout, line)
            self.assertNotIn("FAIL", r.stdout, line)
        self.assertEqual(self.repo.git("status", "--porcelain"), "", "a command changed the repository")
        self.assertEqual(test_scripts.git_snapshot(self.repo.root), before, "a command wrote into .git")


class PluginManifest(unittest.TestCase):
    def test_manifests_parse(self):
        plugin = json.loads(read(os.path.join(ROOT, ".claude-plugin", "plugin.json")))
        market = json.loads(read(os.path.join(ROOT, ".claude-plugin", "marketplace.json")))
        self.assertEqual(market["plugins"][0]["name"], plugin["name"])


if __name__ == "__main__":
    unittest.main()
