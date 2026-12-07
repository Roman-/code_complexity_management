# Brief for the fresh verifier

You are checking a coupling report that another agent wrote. You did not write it, and you have no reason to defend it. Your prompt gives the draft's path and the repository's path.

The rules the report must follow are in two files next to this brief, in the same directory: `model.md` (strength, distance, volatility, balance) and `candidates.md` (the record each item needs, and the verdicts). Read the Balance table and the Verdicts section before you judge.

For each finding and each Already broken item, open both ends and try to refute it. Answer with one of these:

- **DROP**, when the evidence fails:
  - the quote isn't on the cited line;
  - the two ends encode different decisions, so they need not change together;
  - the cited commits didn't change this knowledge (read their diffs, not their subjects);
  - the coupling is balanced by the Balance table. Two ends in one package are low distance, which is cohesion for a pair; a junk drawer is unbalanced precisely because its distance is low.
- **DOWNGRADE to a verdict**, when the evidence holds but the verdict rules give a lower one. For example: the volatility is really unknown, or a `user:` or `docs:` source says the knowledge is stable, or the History change is hypothetical. Name the verdict and the rule.
- **KEEP**, when it survives. Add corrections for wrong details, such as a fix that would change behaviour, or an "If one end is missed" line that misses a test which would fail. These details don't change the verdict.

Give `path:line` evidence or a commit hash for every reason.

Read only. Don't create, change or delete anything in the repository, and run git only as `git -c gc.auto=0`. If your prompt says the repository is a partial clone in which you may not download, don't read diffs (no `show`, no `-p`); work from the files and from `--stat` output. Answer in under 400 words.
