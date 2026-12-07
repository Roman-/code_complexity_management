# The report

Read this at step 9 (and at step 8, before you run the checker, since it checks this format).

Caps:

- at most 5 findings, each under 150 words;
- at most 4 entries in each other section, each under 40 words;
- under 900 words in total.

Paths are relative to the repository root. Quote each line whole; the checker accepts a fragment only if it has 20 or more characters or half the line. The angle brackets are placeholders, not examples to imitate.

```markdown
# Coupling audit: <scope>
History: <the first line of the co-change run you used, with its --since if not 12.months> · Verified by: <fresh subagent | author only>

## Findings
### 1. <the knowledge, in plain words>: <module> ↔ <module>
- Ends: `<path>:<line>` `<exact text>` · `<path>:<line>` `<exact text>`
- Strength / distance: <level> / <level>, because <fact>
- Volatility: <user: "<their words>" | docs: <path> | volatility.py's report-as line for each end, joined by "; ">
- History: <<hash> "<commit subject>" | user: "<their words confirming the change>">
- If one end is missed: <what fails>
- Fix (rung <N>): <what moves where>; deletes `<path>:<start>-<end>`; tests touched: <list | none>
- Check: `<one command the user can run to see the evidence>`

For a junk drawer, replace Ends and Strength / distance with:
- Module: `<path>` · Groups: <group: callers>; <group: callers>

## Already broken
## Questions for you
## Tolerated
## Dropped
## Not checked
```

Leave out any empty section. If there are no findings but other sections have entries, say so in one line under the header. If more than five findings qualify, name the rest in one Not checked entry. If no section has entries, the report is the header, the line "No candidate passed the evidence rules", and up to three lines naming the closest candidates and why each failed.

Put the evidence in each entry of the other sections too: a `path:line` with its quote, or a hash. The checker verifies every citation in the report, not only the findings.
