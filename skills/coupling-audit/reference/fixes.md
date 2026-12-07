# Fixes

Read this at step 7. The last section is for step 10, when the user asks you to apply fixes.

## The ladder

Take the lowest rung that works. Cheaper fixes, which are also easier to undo, come first:

1. Move code so the knowledge sits with its only user.
2. Delete a duplicate rule, keep one owner, and call it.
3. Use the provider's existing public interface instead of reaching in.
4. Narrow what crosses: pass the fields that are needed, not the internal model.
5. Split a junk drawer by moving each group to its callers.
6. Merge packages within one deployable that always change together.
7. Add anything new, whatever you call it: a file, package, class, interface, type, endpoint, queue or config key.
   - Do this only to lower strength across a medium- or high-distance boundary.
   - Name the code fact that rules out each cheaper rung that could apply.

Before you choose, look again at the one or two well-balanced boundaries from your module map. A fix that copies a pattern from this repository beats a textbook one.

For each fix, give what the report's Fix line holds:

- the rung;
- what moves where, each destination as a path that exists (or "new", for rung 7);
- the line ranges it deletes (`path:start-end`);
- the tests that import what moves, or "none".

## Decisions that belong to the user

- adding a runtime call between deployables;
- changing two deployables together;
- choosing sync or async;
- deciding who owns something;
- deciding that a part is core.

A fix that needs any of these goes under Questions for you, with its trade-off.

## Applying fixes (step 10, only when the user asks)

1. Take one finding at a time. If no test covers both ends, say so, and ask before you change anything. Otherwise run the tests, and save the command and its summary line.
2. Apply the fix and run the tests again.
3. Report the measured `git -c gc.auto=0 diff --shortstat`, and use grep to show that the old definition is gone.
4. If your diff touches a test file, stop and show the user the change. Whether a test may change is their decision.
5. Wait for the user's go-ahead before the next finding.
