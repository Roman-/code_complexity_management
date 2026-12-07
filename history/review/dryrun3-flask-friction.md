# Friction log: /coupling-audit src/flask (dry run 3)

## Unclear, contradictory or costly instructions
1. **SKILL.md step 2**: "Use packages or larger units as prefixes, so that CROSS means at least medium distance." `src/flask` is flat: 17 modules in one package, `json/` is the only real subpackage, and `sansio/` has no `__init__.py`. Taken literally, that leaves 2–3 prefixes. I used one per file and re-judged distance per pair. The rule I needed ("A folder is not a package… or a boundary the project documents") is in model.md, which comes only *after* step 3, once the prefixes are chosen.
2. **SKILL.md step 3**: `git log … -- FILE_A FILE_B` lists the union of commits, not the shared ones. I wrote a `comm -12` intersection.
3. **candidates.md, Verdicts**: a Finding needs ≥3 measured days on the lines that hold the knowledge. In a mature library those lines rarely change: 0 Findings. report.md has no slot for "no Findings, but Questions", so I added a free sentence, which the checker accepted.
4. **model.md** never says how to combine the two ends' volatility (Q1: provider 2 days, consumer 0; Tolerated 4: one end 1 day, the other 0).
5. **SKILL.md step 8.1**, "never by rewording until it passes", contradicts word-cap FAILs, which only rewording can clear.
6. **report.md header**, "the co-change command's first line": unclear which run to quote after the THIN rerun. I quoted the 36-month one.
7. **candidates.md**: "An import, signature or type annotation… is never the quote." Tolerated item 4 quotes a signature default (`blueprints.py:30`). Neither the checker nor the verifier flagged it.

## Reference files
- model.md: read in full after step 3's command, as instructed.
- candidates.md: read in full at step 5.
- fixes.md: read in full at step 7, after the records and verdicts were written.
- report.md: read in full at step 8, before writing the draft.
- verifier-brief.md: **not read by me**. Only the subagent read it.
- agents/coupling-verifier.md: not read.
- Script sources: not read. I used only `--help`.

## Scripts
- **cochange.py**: fast; THIN at 12.months, fine at 36. It tags manifests as CROSS (`pyproject.toml`; `tox.ini`, gone at HEAD).
- **volatility.py**:
  - One run (`helpers.py` 402–585) went past the 120 s Bash timeout while fetching blobs, with no progress output.
  - The `report as:` line leaves out the `--exclude` list, so the report can't show which commits were excluded.
  - It uses committer dates (c2705ffd: 2025-09-19); step 3's `git log` shows author dates (2025-09-12).
  - About half the counted commits were marked "review"; deciding exclusions took about 10 diff reads.
- **check_report.py**:
  - Pre-verify FAILs: "Questions entry 1: 45 words", then 42, then 41, then OK.
  - Post-verify FAIL: "40 words; the cap is under 40". I cut "template".
  - **I cleared every FAIL by rewording only.** No FAIL concerned evidence.
  - Probe (temporary copy of the draft): it caught a wrong line number and a fake hash. **False negative**: "measured: 3 days (d718ecf6)", a count that doesn't match its single hash, passed.
  - It also passed my false claim "a one-sided rename silently disables automatic OPTIONS" (`tests/test_basic.py:40` catches it). I fixed that myself.

## What the verifier changed
All 10 items came back KEEP. It sent three corrections:
- **Q1 fix**: register the processor in both Flask and Blueprint, because blueprints carry their own copy (`sansio/blueprints.py:410`, `app.py:620-625`). I confirmed this and applied it.
- **Q2 fix**: sansio's `default_config` has no value, and subclasses replace it. I applied this as "subclasses extend it". I rejected its suggested `config.get(…, True)` because that would create a second copy of the default.
- **Tolerated 3**: it counts fbb6f0bc, which created `_CollectErrors`, as 1 day. That contradicts model.md's rule that the creating commit is left out, so I kept 0 days and named fbb6f0bc in the entry.

Cost: 19 tool calls, about 59k tokens, 132 s.

## Cost
- About 72 tool calls by me.
- Skill files: 5 read in full.
- Flask: 2 files read in full, 8 in part (`app.py`, `sansio/*`, `templating.py`, `ctx.py`, …), about 6 more grepped.
- About 20 volatility runs.

## Target repository at the end
`git -c gc.auto=0 status --porcelain` printed nothing (exit 0). The working tree is clean.
