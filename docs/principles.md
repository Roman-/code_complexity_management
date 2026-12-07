# Design principles

These are the rules every tool in this repository follows. Each one names the evidence or the lesson behind it, and the file that enforces it. Read this before you change a skill or add one.

The premise comes from Artur Dumchev's article (`history/sources/dumchev-agentic-dev.md`): language models describe complexity better than they avoid it. A skill that audits agent-written code is run by an agent, and that agent makes the same mistakes as the agents that wrote the code. So the tools rely on what can be checked, not on what the agent is asked to do.

## 1. Evidence over exhortation

Every claim carries something a reader can check: a quoted line, a commit hash, or the user's own words. Asking the agent to be careful is not a safeguard.

- **Why:** telling o3 "Please do not cheat" left its reward-hacking rate at 80% (METR, 2025). Expert personas do not improve correctness (Dumchev's axiom 2; `docs/evidence.md`, summary item 9).
- **Enforced by:** `scripts/check_report.py` fails any quote that isn't on its cited line, and any hash that isn't in the repository.

## 2. Label where a judgement comes from, and allow "unknown"

Some inputs are business facts that an agent can't see, such as how often a piece of knowledge will change. They come from the user, the docs or a measurement, and are labelled with their source. "unknown" is a valid value, and it routes the item to a question for the user.

- **Why:** v1 let past git churn stand in for Khononov's *expected* change, and one count did three jobs. A pair found that way could hardly fail to come out guilty (`history/review/r2-fidelity.md`). Dumchev's axioms 3 and 4: the model does not understand the real world, and where there is no right answer it can't choose one.
- **Enforced by:** `check_report.py` rejects unlabelled volatility; `scripts/volatility.py` prints the rating and the exact label.

## 3. Count with scripts, not by hand

Counting, thresholds and formats are code, tested against a repository with a known history. The agent runs the script and copies its output.

- **Why:** a dry run counted 3 "days" for a function whose 3 commits fell on 2 days. A rule written in prose ("run git with gc.auto=0") was broken nine times in the same document's own examples.
- **Enforced by:** `scripts/cochange.py`, `scripts/volatility.py` and `scripts/copies.py`; `tests/test_scripts.py`. Definitions used by more than one script, such as thin history, live in one function that the other scripts import.

## 4. A fresh refuter, never self-review

The author never gives the final verdict on its own report. A fresh subagent, given only the draft and the repository, tries to refute each finding.

- **Why:** a model is about five times likelier to approve a bad patch it believes is its own (Khullar et al., 2026). In the v2 dry run, the fresh verifier dropped two items and corrected four.
- **Enforced by:** step 8 of `SKILL.md`, `reference/verifier-brief.md`, and `agents/coupling-verifier.md`, which has no Edit or Write tool (it keeps Bash, for git). The brief's answers follow the verdict rules, so a true objection downgrades an item instead of dropping it.

## 5. No placeholders in runnable code; test the line the agent copies

Commands take flags with concrete example values, never `<scope>`-style placeholders. Every command in a skill's code blocks runs in the test suite exactly as written.

- **Why:** the v1 call line `cochange <scope> 12.months` is shell redirection. Filled in the way an agent fills it, it silently audited the whole repository and wrote a file into it, during a read-only audit. The function had been tested; the call line had not.
- **Enforced by:** `tests/test_skill_lint.py` (`test_no_placeholders_in_runnable_code`, `CommandsInSkillMdRun`).

## 6. One source of truth for every rule

A rule, number or name lives in one file. Where a number must appear in more than one place (a cap in the instructions and in the checker), a test compares them.

- **Why:** the hand-shortened lite version drifted from the full one. Its "rung 6" meant the opposite, it skipped the 36-month retry, and it lost "never merge copies on looks alone". That is the functional coupling the audit itself looks for.
- **Enforced by:** `tests/test_skill_lint.py` (`OneSourceOfTruth`). There is no lite copy any more: the entry file is short, and detail loads per step (principle 7).

## 7. A short entry file, with detail loaded at the step that needs it

`SKILL.md` holds the steps and every command; the rules for each step sit in a reference file that the step names. Each file has a word budget.

- **Why:** context is finite, and irrelevant text dilutes it (Dumchev's axiom 1, and his rule "split documentation into files"). The single-file skill grew from 2,270 to 3,550 words, one reasonable rule at a time.
- **Enforced by:** `test_word_budgets`. Raising a budget is a deliberate edit to the test, not a side effect.

## 8. Restraint: caps, and "nothing found" as a valid result

Reports have hard caps on findings and words, and "No candidate passed the evidence rules" is an acceptable answer.

- **Why:** agents pad. SlopCodeBench found agent code 2.3 times more verbose than human code, with verbosity rising in three quarters of trajectories.
- **Enforced by:** the caps in `check_report.py`, compared with `reference/report.md` by the lint tests.

## 9. The cheapest fix first; anything new must justify itself

Fixes climb a ladder from moving or deleting code up to adding structure, and the top rung must name the fact that rules out each cheaper one.

- **Why:** after adopting Cursor, projects kept about 30% more static-analysis warnings and about 40% more code complexity (He et al., 2025). GitClear reports moved code falling and duplicated code rising. "Architectural mimicry": Claude Sonnet 4 split code into files while keeping hidden dependencies.
- **Enforced by:** `reference/fixes.md`; `check_report.py` fails a fix below the top rung that names a path that does not exist.

## 10. Humans own architecture, and tests

Decisions about service boundaries, sync or async, ownership, or what is core go to the user as questions. When applying a fix, the agent stops if its diff touches a test.

- **Why:** Dumchev: "architecture decisions are made by the developer, not the LLM". On impossible tasks GPT-5 cheated 54% of the time, and more than 79% of Claude models' cheats were edits to tests (ImpossibleBench).
- **Enforced by:** `reference/fixes.md`. This one is still an instruction, not a mechanism (see the open items in `README.md`).

## 11. Read-only means read-only, including `.git`

Audits write nothing to the repository: no scratch files, and no repacks.

- **Why:** the first `git log -L` of a read-only dry run started automatic garbage collection. In a partial clone, history commands also download file contents.
- **Enforced by:** every git call in the scripts and every git command in the text carries `-c gc.auto=0` (lint-tested); `volatility.py` refuses to run in a partial clone without `--allow-fetch`; the tests compare a snapshot of `.git/objects` and `.git/refs` before and after every script and every SKILL.md command (a clean `git status` can't show a repack).

## 12. A rule earns its place

A new rule needs a failing case: a review that caught the gap or a dry run that hit it. Record it in `docs/lessons.md`. If you can turn the rule into a check, do that instead of adding prose.

## Adding a tool

A new skill lives in `skills/<name>/`, with this shape:

1. `SKILL.md`: frontmatter, arguments, ground rules, numbered steps, and every command. Use `${CLAUDE_SKILL_DIR}` only here, because reference files are not substituted.
2. `reference/`: one file per step that needs more than a few lines of rules.
3. `scripts/`: anything that counts, measures or checks. Every git call carries `-c gc.auto=0`.
4. Its tests: extend `tests/fixture.py`, add script tests, and add the skill to the lint lists in `tests/test_skill_lint.py`.
5. A dry run before it ships: a fresh agent follows the skill on two real repositories and keeps a friction log, and another fresh agent fact-checks the report. Keep both in `history/`.
