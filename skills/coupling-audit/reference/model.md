# The model

Read this before you look for candidates. The model comes from Vlad Khononov, *Balancing Coupling in Software Design*.

A **module** is a unit that has three things:

- a purpose you can state without listing its contents;
- a public interface;
- the potential to be built and tested on its own.

A service, a package, a class and a function can all be modules. Modules that work together are coupled, and that can't be removed. What you can design is how much knowledge crosses between them, how far it travels, and how often it changes.

## Strength

Strength is what the consumer knows about the provider. The levels, from weakest to strongest:

| Level | The consumer knows | Signals |
|---|---|---|
| Contract | only an interface designed for integration | a DTO, API schema or published interface; the provider's internals can change without the consumer noticing |
| Model | the provider's internal model | ORM entities or internal domain objects crossing the boundary; a shared "common models" library |
| Functional | the same rule or behaviour | a business rule implemented twice; "call A before B"; flags that tell the callee what to do; mutable state one module writes and another reads |
| Intrusive | implementation details | another module's tables, files or caches read directly; private or internal names imported; reflection or monkeypatching; log lines or error text parsed |

## Distance

Distance is how far the knowledge travels:

- **Low:** the same function, class, file or package.
- **Medium:** another package in the same deployable.
- **High:** another deployable, another repository, another team, or third-party code.

A folder is not a package. Medium needs a package boundary in the language, or a boundary the project documents. High needs a fact: a separate manifest or build target, CODEOWNERS, or the user's word. Without that fact, use the lower level.

## Volatility

Volatility is how often the knowledge will change. That is a business fact you can't see, so take it only from the sources below, and label it with the one you used.

- **`user:`** their words, from the arguments or the conversation, in quotes.
- **`docs:`** an ADR, README or roadmap that says this knowledge will change, or that it is frozen. Give its path.
- **`measured:`** the distinct days on which the lines holding the knowledge changed. Use the volatility command in SKILL.md (step 6), with the same `--since` and `--ignore` as the co-change command, once for each end.
  - Give it the whole function or block, not one line.
  - It leaves out the commit that created the lines, and with `--range`, the commits inside an audited range. It marks for review the commits that touch many files and the ones whose subject sounds like a sweep.
  - Read each marked diff. Rerun with `--exclude` and those hashes for commits that only reformat, retype, rename or edit comments, or that change something the other end does not rely on.
  - If it prints MOVED?, the lines may have arrived from elsewhere in that commit, and their earlier history is not counted. Unless the rating is already HIGH, leave the volatility unknown and name that commit in the record.
  - The knowledge's volatility is the higher of the two ends' ratings. Copy both `report as:` lines into the record, joined by a semicolon. Don't recount by hand: one session's twenty commits are one day.
- **`unknown`:** if none of the above applies.

How to rate the result (the script prints the rating for `measured:`):

- **High:** the user or the docs say so, or the knowledge was measured on 3 or more days.
- **Low:** the user or the docs say it is frozen, or it was measured at 0 in a window that isn't thin.
- **Unknown:** 1–2 days, or 0 in a thin window.

How often a file changes is not how often this knowledge changes. Code you don't own (packages, external APIs) changes on someone else's schedule. Treat intrusive coupling to it as high volatility, unless the version is pinned and the user says upgrades are rare, or a test run against the upstream's latest version would catch the break.

## Balance

Modularity is strength XOR distance, and low volatility excuses an imbalance:

| | Low distance | Medium or high distance |
|---|---|---|
| **High strength:** functional, intrusive, or model across deployables | Cohesion: fine | **Unbalanced** |
| **Low strength:** contract, or model within one deployable | A junk drawer if the members are unrelated: **unbalanced** | Loose coupling: fine |
