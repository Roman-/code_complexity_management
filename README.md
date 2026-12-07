# Code complexity management

Claude Code tools for keeping agent-written code manageable. Coding agents add complexity faster than they remove it: duplicated rules, code split into files that stays entangled, abstractions nobody needed. They also describe good design better than they practise it. The tools here are built for that: they are run by an agent and assume it makes the same mistakes. So every claim they make carries evidence, which a script checks and a fresh agent then tries to refute.

The first tool is **coupling-audit**. Point it at a repository, a directory or a git range. It finds knowledge shared across more distance than its rate of change can afford, using Vlad Khononov's model of balanced coupling, and reports a few findings, each with the smallest fix.

## Install

As a plugin, which includes the read-only verifier agent:

```bash
claude plugin marketplace add /home/roman/code_complexity_management
claude plugin install code-complexity-management@code-complexity-management
```

For a single session, start Claude Code with `claude --plugin-dir /home/roman/code_complexity_management`.

As a plain skill, without the verifier agent (the skill then uses a general-purpose subagent):

```bash
ln -s /home/roman/code_complexity_management/skills/coupling-audit ~/.claude/skills/coupling-audit
```

## Use

```text
/code-complexity-management:coupling-audit src/app
/code-complexity-management:coupling-audit HEAD~20..HEAD  billing changes weekly; reporting is frozen
```

As a plain skill the command is `/coupling-audit`. You can also just ask Claude about coupling, module boundaries, or why one change keeps forcing edits elsewhere. The audit is read-only. It replies with a report of at most five findings and under 900 words. If you later ask it to apply a fix, it does one finding at a time and stops if its change touches a test.

## How the audit works

1. It reads the team's intent (ADRs, READMEs, CODEOWNERS) and maps the modules.
2. `cochange.py` mines git for files that change together.
3. Seven detectors find candidates: co-change across modules, private reach, shared literals, foreign data, internal models across deployables, junk drawers, and copies (`copies.py` lists names defined in more than one file).
4. Each candidate is recorded with two quoted ends, a commit that changed both (or the user's confirmation), and a labelled volatility whose source is the user, the docs, or `volatility.py`'s count of distinct days. A Finding needs all three, with high volatility.
5. Each candidate gets a verdict: Finding, Already broken, Question, Tolerated or Dropped.
6. Fixes climb a seven-rung ladder, cheapest first; adding anything new is the top rung.
7. `check_report.py` checks every quote, hash and cap. Then a fresh agent tries to refute each finding.

## Layout

```text
skills/coupling-audit/
  SKILL.md              the steps and every command (at most 1,400 words, enforced by a test)
  reference/            the rules, one file per step, read when the step starts
  scripts/              cochange.py, volatility.py, copies.py, check_report.py
agents/coupling-verifier.md   the fresh refuter, without Edit or Write tools (plugin installs only)
tests/                  a fixture repository with a known history; script tests; lint of the skill text
docs/principles.md      the design rules every tool here follows, with their evidence
docs/evidence.md        research on how coding agents affect code over time
docs/lessons.md         what reviews and dry runs caught while the skill was built
history/                earlier versions, the blind reviews, dry-run reports, the source articles
```

## Tests

```bash
python3 -m unittest discover -s tests
claude plugin validate .
```

The tests build a git repository with a known history and run the scripts against it. They also run every command in `SKILL.md`'s code blocks exactly as written. They check the skill's text against the rules the project learned the hard way:

- every git command disables automatic garbage collection;
- no command contains a placeholder;
- each number shared between the instructions and the checker matches;
- each file stays within its word budget.

## Status and open items

- The thresholds (5 findings, 900 words, 3 distinct days for high volatility) were tuned on three dry runs over two codebases. Larger repositories may need different ones.
- "Stop if the diff touches a test" is still an instruction. A hook could enforce it.
- The checker can't tell whether a `user:` or `docs:` volatility really says "changes often"; the verifier judges that.
- Not built yet: a gate for a single agent session's diff, covering edited tests, lines added against lines deleted, whole files copied, and interfaces with one implementation. The range mode of coupling-audit already looks for some of these signals. Per `docs/principles.md`, a new tool should start from a failing case.
- `history/private/` holds dry-run material from a private repository. It is git-ignored.

## Sources

- Vlad Khononov, *Balancing Coupling in Software Design* (2024), and SE Radio episode 662, on complexity versus modularity:
  - original podcast: <https://se-radio.net/2025/04/se-radio-662-vlad-khononov-on-balancing-coupling-in-software-design/>
  - compiled text: <https://gist.github.com/Roman-/efa62e913190a1df27986b6ae42a6a2f>
  - local copy: `history/sources/khononov-coupling.md`
- Artur Dumchev, "Поэзия агентной разработки, или как теперь писать код" (Habr, 2026):
  - original, in Russian: <https://habr.com/ru/articles/1092802/>
  - compiled text: <https://gist.github.com/Roman-/9fb751abb9541c6c249c7fd633386b3b>
  - local copy: `history/sources/dumchev-agentic-dev.md`
