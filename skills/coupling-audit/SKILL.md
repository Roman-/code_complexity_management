---
name: coupling-audit
description: Audit a repo, directory, module or git range for unbalanced coupling (knowledge shared across more distance than its rate of change can afford) and report a few evidence-backed findings, each with the smallest fix. Use when asked about coupling, modularity, module or service boundaries, architecture erosion, a distributed monolith, why one change keeps forcing edits elsewhere, or what structure a recent agent session added. Not for line-level review, bug hunting, style, or the complexity of a single function.
argument-hint: "[path | module | git-range] [notes: what is core, what changes often]"
---

# Coupling audit

## How this skill is laid out

This file holds the steps and every command you run. The rules for each step are in a reference file, named at the step. Read that file in full when you reach its step: the summaries here are reminders, not enough to do the step.

- Reference files: `${CLAUDE_SKILL_DIR}/reference/`
- Scripts: `${CLAUDE_SKILL_DIR}/scripts/`. Run them as shown. Don't retype their logic, and don't count by hand what a script counts.

## Arguments

The arguments are `$ARGUMENTS`. The first word is the scope (a path, a module name or a git range), and anything after it is the user's notes. If the first word is not an existing path, a module you can locate, or a range git can resolve, treat all of the arguments as notes. If there is no scope, use the one the user named in the conversation; if they named none, audit the whole repository.

## Ground rules

- Steps 1–9 are read-only. Don't edit, create or delete anything in the repository, and don't stage, commit or switch branches. Scratch files go outside the repository.
- Write every git command as `git -c gc.auto=0 …`, because even a read can start a repack. The scripts already do.
- Run the commands from the repository root. Give the report as your reply; write it into the repository only if the user asks.
- Before step 1, check the clone:
  - If `git -c gc.auto=0 config --get-regexp 'remote\..*\.promisor'` prints anything, it is a partial clone: diffs, `show` and the volatility command download file contents into `.git`. Ask the user first. If they agree, pass `--allow-fetch` to the volatility command and the checker. If they decline, or nobody can be asked, skip the range diff stats, label measured volatility `unknown`, and tell the verifier not to read diffs.
  - If `git -c gc.auto=0 rev-parse --is-shallow-repository` prints `true`, history is cut: label measured volatility `unknown`, and say so in the header.

## Why the rules are strict

This audit looks for coding agents' mistakes (duplicated rules, files split while the parts stay entangled, abstractions nobody needed), and you are a coding agent: you will describe good design more easily than you practise it. So every claim carries evidence that someone else can check: a quoted line, a commit hash, or the user's own words. A script checks the evidence and a fresh agent tries to refute it (step 8). "No candidate passed the evidence rules" is a valid result.

## Procedure

### 1. Scope

- **A path:** audit coupling inside it and across its edge.
- **A module name:** find its path first; git is silent about a path that doesn't exist.
- **A git range A..B:** audit only the coupling that the range added or strengthened. Read surrounding code only to judge it.
  - B must be checked out with a clean working tree, since the checker reads the files. If it isn't, ask the user; you may not switch branches.
  - Pass the range's start to every co-change run (`--rev`), and the range to the volatility command and the checker (`--range`): commits inside it are not evidence for the coupling they added.
  - Also run these two (example range). Many insertions with few deletions, or whole files copied, show where to look; they are not evidence.

  ```bash
  git -c gc.auto=0 diff --shortstat HEAD~20 HEAD
  git -c gc.auto=0 diff -C -C --diff-filter=C --name-status HEAD~20 HEAD
  ```
- **More than about 200 source files in the scope:** after steps 2 and 3, audit only the modules in the top five CROSS pairs and those with the most imports from other modules, never chosen by size or name. List the rest under Not checked. Subagents may take one area each. Give each the paths of `model.md` and `candidates.md`, the volatility and copies commands with your flags, the module map, the user's notes and its area. Each returns only candidate records and changes nothing.

### 2. Read the model and the intent, then map

Read `${CLAUDE_SKILL_DIR}/reference/model.md` now: the map depends on what counts as a module and as distance.

Then read what the team wrote (ADRs, AGENTS.md or CLAUDE.md, module READMEs, CODEOWNERS): which boundaries are deliberate, what will change, who owns what.

Then list the modules one level below the scope. If the scope is the whole repository, start at the top source package (for example `src/app/`, not `src/`), or at the level the user named. If files sit directly in that package, list the package itself as a module too. For each module, note what it does, its public surface, and its path prefix. Use packages or larger units as prefixes, so that CROSS means at least medium distance; a flat package gives few prefixes, and that is right. Note one or two boundaries that are already well balanced. The map is working notes, not part of the report.

### 3. Measure the history

Run this with your scope and module prefixes in place of the example values:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/cochange.py" --scope src/app --modules src/app/billing src/app/orders --since 12.months
```

- If it prints THIN HISTORY, rerun with `--since 36.months`. If it is still thin, measured volatility is unknown.
- `--ignore` takes a regex for generated or data files; `--help` lists the rest. Pairs tagged `outside` involve a file in none of your modules.
- A pair is a pointer, not proof. Release, version-bump and formatting commits make pairs too. Before you rely on a pair, list the commits that changed both files, and read them (example paths; widen `--since` to look further back):

  ```bash
  python3 "${CLAUDE_SKILL_DIR}/scripts/cochange.py" --pair src/app/billing/rules.py src/app/orders/service.py --since 12.months
  ```

### 4. Check in once

Skip this if the run is unattended or the user gave notes. Else show the module map and the top of the script's output in under 15 lines, and ask which areas are core (likely to change), which are supporting or frozen, and which matter most. The answers are `user:` volatility.

### 5. Find candidates

Read `${CLAUDE_SKILL_DIR}/reference/candidates.md`. Run its seven detectors (plus the range signals, for a git range), and record which detector found each candidate. The copies detector has a script (example scope):

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/copies.py" --scope src/app
```

### 6. Judge each candidate

Open both ends, keep one record per candidate as `candidates.md` lays out, and give each a verdict: Finding, Already broken, Question, Tolerated or Dropped. Measure volatility at each end with this command (example values again; give it the whole function or block):

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/volatility.py" src/app/billing/rules.py --lines 40,62 --since 12.months
```

### 7. Choose the smallest fix

Read `${CLAUDE_SKILL_DIR}/reference/fixes.md`. Take the lowest of its seven rungs that works. Anything new is rung 7, and must name the fact that rules out every cheaper rung. Decisions reserved for the user become Questions.

### 8. Verify

You will believe your own report, so a script and a fresh agent check it.

1. Read `${CLAUDE_SKILL_DIR}/reference/report.md`, and write the draft in its format to a scratch file outside the repository. Then run the checker on it (the draft's path is an example):

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/check_report.py" /tmp/coupling-draft.md
   ```

   Clear a word-cap FAIL by cutting words. Clear every other FAIL by correcting the evidence or moving the item to the verdict its evidence supports, never by rewording the claim until it passes. Rerun until it prints OK.
2. Start a fresh subagent: an agent type ending in `coupling-verifier` if one is available, otherwise a general-purpose one. Give it only the brief `${CLAUDE_SKILL_DIR}/reference/verifier-brief.md` (to read and follow), the draft's path, the repository's path, and whether it may read diffs in a partial clone. Not your notes, not this conversation.
3. Apply its answers: DROP moves the item to Dropped, DOWNGRADE to the verdict named; make its corrections. Reject an answer only with evidence that refutes it. Rerun the checker. The header says how the report was verified ("author only" if no subagent could start).

### 9. Report

Reply with the report: at most 5 findings, and under 900 words.

### 10. Applying fixes, only when the user asks

Follow the last section of `fixes.md`: one finding at a time, tests before and after, and stop if your diff touches a test.
