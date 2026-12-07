# Finding and judging candidates

Read this at step 5, after `model.md`. It covers steps 5 and 6.

## Detectors

Record which detector found each candidate:

1. **A CROSS pair** from the co-change command.
2. **Private reach:** imports of another module's private or internal names (a leading underscore, `internal`, `impl`), reflection, or monkeypatching.
3. **A shared literal:** the same non-trivial string or number in two modules, outside tests, such as status names, keys, table names or magic values.
4. **Foreign data:** queries against tables, files or caches whose schema another module owns.
5. **An internal model** crossing a deployable boundary.
6. **A junk drawer:** a module whose members don't reference each other (check with grep) and whose callers come from unrelated modules.
7. **Copies:** a function, method or class defined in more than one file (the copies command in SKILL.md lists them). Most are overrides or unrelated names. Compare the definitions that look alike, line by line: copies that already disagree are Already broken, and the rules under "Copies of a rule" decide the rest.

For a git range, also look for:

- new imports across modules;
- new shared types;
- new files named only "util", "helper", "common", "manager" or "base";
- an interface or base class with one implementation;
- a wrapper that only forwards calls;
- assertions loosened or deleted.

Names, file sizes, file counts and import counts tell you where to look. They are never evidence.

A CROSS pair where neither file imports or calls the other is the hardest coupling to see. Look for a rule, format or order that both files assume.

If the user suspects a coupling, treat it as a candidate like any other. If it fails, say so in one line.

## The record

Open both ends and read the whole function at each (and the whole class, if it is short), not just a window around the line. Keep one record per candidate in a scratch file outside the repository, and write the report from those records, not from memory.

**For a pair, record:**

- **Ends:** for each end, `path:line` and the exact text of that whole line. Paths are relative to the repository root. The provider's line holds the knowledge. The consumer's line *uses* it: a field it reads, a value it compares, a rule it repeats. An import, signature or type annotation only shows that a dependency exists, so it is never the quote.
- **Knowledge:** one sentence. Name an identifier, literal or table that appears at both ends, in backticks. If the knowledge is an order or format with no shared name, quote the line at each end that encodes it.
- **Strength and distance:** the two levels, and the fact behind the distance.
- **Volatility:** labelled with its source, as `model.md` describes.
- **History:** the hash of a commit in which both ends changed for one requirement, or the user's words confirming such a change (`user: "…"`). If there is neither, write the change you imagine and label it `hypothetical`.
- **If one end is missed:** what fails when a change updates one end but not the other: a compile error, a failing test, or nothing until production.

**For a junk drawer, record:**

- the module;
- its groups of members, each with its callers and volatility;
- a commit that touched one group and made the reader pass through others.

## Copies of a rule

Two copies are the same knowledge only if one of these holds:

- some commit changed both;
- a commit fixed one after the other had changed;
- the user or the docs say they must agree.

Copies with no such evidence go under Questions for you ("Must X and Y stay equal?"). That includes fresh copies in a git range. Never merge copies on looks alone: merging two decisions that only look alike creates coupling.

## Verdicts

- **Finding:** it is unbalanced, its volatility is high, and History names a real commit or a change the user confirmed.
- **Already broken:** copies of the same knowledge already disagree. Report this whatever the volatility or distance, because it is a defect now.
- **Question:** it is unbalanced, but its volatility is unknown or its change is only hypothetical. Ask "Will X change?", and say what it costs if the answer is yes.
- **Tolerated:** it is unbalanced, but its volatility is low. Record the constraint, and what would turn it into a problem.
- **Dropped:** it is balanced, or the evidence failed.

In a git range, commits inside the range count neither as History nor as volatility: a change is not evidence for itself. So coupling the range added is a Question, unless the user confirms both that it will change and a change that would touch both ends. Coupling that existed before the range and that the range strengthened is judged on its history before the range.

Rank findings by these, in order:

1. silent failures first (nothing catches a missed end);
2. distance;
3. strength;
4. distinct days of co-change.

If more than five qualify, report the top five, and name the rest in one Not checked entry.
