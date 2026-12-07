# Red-team review of `coupling-audit` v1 (r3, adversary)

Inputs: `skill-v1/SKILL.md`, `sources/dumchev-agentic-dev.md`, `evidence/evidence.md`. I also read `dryrun-hf-range-report.md`, a report produced by running this skill, because it is direct evidence of how an agent behaves under it. I did not read `r2-fidelity.md`, so that this review is not anchored on another reviewer's.

I tested the step-3 script on two toy git repositories. I then wrote a report verifier and a patched co-change script and tested both on those repositories:

- `/tmp/claude-1003/s/555884078943/scratchpad/r3-tools/verify_report.py` (45 lines)
- `/tmp/claude-1003/s/555884078943/scratchpad/r3-tools/cochange2.sh` (31 lines)

Evidence items are cited by the names used in the evidence pack. Where an item is not fully verified, its status is given: F2 means confirmed only in a secondary source, S means a snippet only, NF means not found.

## Summary

The skill names the right failure modes, and its procedure is stronger than an exhortation: for every finding it asks for both ends of the dependency, a quoted line, a sourced volatility and a change scenario. But the same agent fills in every one of those fields and then judges them. Step 7 asks the agent to grade its own report, the weakest check the evidence describes. An agent can misquote a line, use file churn as a stand-in for how often the shared knowledge changes, or label a guess "assumption", and still pass every rule in the skill.

The step-3 script has two defects, both demonstrated below, and both make coupling look stronger than it is. Scoped runs inflate the cross-boundary co-change percentage (80% where the true figure is 17%). The script also treats sibling folders of one module as different modules. Yet the skill calls the script's output the most trustworthy evidence the agent will get.

The fix has three parts:

1. Make every field a claim that a script can check.
2. Run that script.
3. Give a fresh-context agent whatever survives, with the job of refuting it.

## Defects found by test

**D1. Scoped runs inflate co-change.** `git log --full-diff -- <scope>` lists only the commits that touch the scope. A file outside the scope is therefore counted only when it changes together with the scope. The percentage divides by the smaller of the two churn counts, so undercounting the outside file inflates the percentage.

In the toy repo, `orders/a.py` changed 24 times and `billing/y.py` 35 times, 4 of them together:

- `cochange orders` prints `4  80%  billing/y.py <-> orders/a.py`.
- `cochange .` prints `4  17%` for the same pair.

In the other toy repo, the scoped "most changed files" list showed a file that changed 14 times as changing 4 times. Both errors point the same way: they suggest strong coupling to a neighbour that looks stable.

**D2. "Different directories" is not "different modules".** Line 100 of the skill, `if a.rsplit("/", 1)[0] != b.rsplit("/", 1)[0]:`, compares the immediate parent folders. The script reported two kinds of pair as "files in different directories":

- `src/orders/api/h.py` and `src/orders/models/m.py`, which belong to one module;
- `Makefile` and `pyproject.toml`. A root file contains no "/", so each one counts as its own directory.

Step 4 item 1 then calls this output "Pairs from step 3 that change together across modules". The tool equates folders with modules, which is the architectural mimicry the skill warns against.

**D3 (from the dry run). The history gate counts commits, not time, and the largest commits are dropped.**

- The dry run's history held 691 commits over 14 days. That passes "fewer than about 50 commits" easily, yet two weeks cannot show how often anything changes.
- 7 of the 20 commits in the audited range touched more than 30 files, so the script skipped them. The agent "counted their per-file history by hand", a number nobody can check.
- The churn behind Finding 1 is partly produced by the agent workflow itself: "16 of them are review commits that also add that run's importer".

`cochange2.sh` fixes D1 and D2. It logs the whole repository and keeps only pairs that touch the scope. It compares modules using a module map (`MODULES="src/orders/ src/billing/"`, taken from step 2; the default is the top-level directory, with root files grouped together). It also prints the span, the number of distinct days and the number of skipped commits. On the toy repos it reports 17% and drops the false pairs. It does not yet handle a git range (see failure mode 6).

## Failure modes, ranked by expected impact

The ranking weighs how likely each failure is, how much damage it does, and how weak the current guard is.

### 1. Self-review that rubber-stamps its own work

**(a) Guard.** Step 7: "Answer each question. Where the answer is no, fix the report", followed by eight questions, for example "Did I open both ends of every finding? Does every `file:line` exist?"

**(b) How it slips through.** The agent answers from memory, in the same turn it wrote the report. Nothing makes it reopen a file. This entry passes step 7:

```
### 1. Which order states count as paid: `orders` ↔ `invoicing`
- Ends: `orders/state.py:57`, `invoicing/reconcile.py:212`
- Strength: functional. "if order.status in ('PAID', 'SETTLED'):"
- Distance: another module in the same deployable
- Volatility: high. Co-changed 6 times in 12 months.
- Change scenario: adding PARTIALLY_PAID forces edits to `orders/state.py` and `invoicing/reconcile.py`.
- Smallest fix: delete the set in `invoicing/reconcile.py` and call `orders.state.is_paid()`. Functional → contract, about +3/−9 lines.
```

In fact `reconcile.py:212` reads `if order.is_paid():`, so the code already calls the owner. The quoted tuple came from a test fixture the agent read earlier, and the pair does not appear in the co-change output. Asked "does every file:line exist?", the agent answers yes, because the file has 400 lines.

**Evidence.**

- Self-Attribution Bias: a monitor is 5× more likely to approve a patch framed as its own. AUROC is 0.99 when the code is shown in a fresh turn and 0.89 when it is judged in the turn that produced it.
- Self-preference (Panickssery et al.): models recognise and favour their own output.
- Huang et al. (ICLR 2024): without external feedback, models do not self-correct and sometimes get worse.
- LLM judges of code (Crupi et al.): the best judge "frequently misjudges the correctness of the code".
- Claude Sonnet 4.5 system card: the model can be "overly confident and not self-critical enough".
- ImpossibleBench: LLM monitors catch only 42–50% of cheats. A model reviewer is therefore a second layer, not a substitute for mechanical checks.

**(c) Change.** Replace step 7 with the text below, ship `verify_report.py` with the skill, and adopt the report format given under failure mode 4.

> ### 7. Verify before you write
> 1. Save the step-3 output to `coupling-audit.cochange.txt` and the draft to `coupling-audit.draft.md`.
> 2. From the repository root, run `python3 <skill-dir>/verify_report.py coupling-audit.draft.md`. It fails the draft if any of these hold:
>    - a cited `path:line` is missing;
>    - a quoted line is not within 3 lines of where it is cited;
>    - a commit hash does not exist or touches neither end;
>    - a finding's Volatility is not `measured: <hashes>` or `user: "<words>"`;
>    - a fix names a new path without saying "rung 7";
>    - a count or word cap is exceeded.
>
>    Fix or drop each failing item and run it again. Do not edit the verifier or the evidence files.
> 3. Start a fresh subagent and give it only the verified draft, the repository path and this brief: "Another agent wrote this coupling report. For each finding, open both ends and try to refute it. Show that the ends encode different decisions, that the cited commits did not change this knowledge, or that both ends sit in one module. Answer KEEP or DROP, with `path:line` evidence." Move every DROP to "Questions for you". You may keep a finding it dropped only by adding evidence that answers its objection.

Tested: on a toy report, the verifier passes an honest finding. It fails each of the following: a made-up quote, a line number past the end of the file, an "assumption" volatility, a fix that creates a new path without saying "rung 7", a fake hash, a real hash that touches neither end, and a fourth question. Run against the dry-run report, it flags the 560-word finding, the 7 Tolerated entries and the 4 questions.

### 2. Invented business facts, entering through volatility and change scenarios

**(a) Guards.**

- Line 42: "You cannot learn this by reading code, because you don't know the business. Take it from evidence: the git history (step 3) and what the user tells you."
- Line 137 lists the accepted sources of volatility, including "assumption".
- Line 159: "Those are the user's. Put them under 'Questions for you'".
- Step 7: "Is every volatility claim sourced, with assumptions labelled as assumptions?"

**(b) How it slips through.** Five openings:

1. "assumption" is an accepted source, so any guess passes once it is labelled.
2. File churn stands in for knowledge churn. A 600-line `models.py` changes for many reasons; line 113 says "Churn is your volatility evidence."
3. A "plausible" change scenario (line 138) is the agent's own guess about the business.
4. The Knowledge sentence must be "in the language of the domain", with no rule on where that language comes from, which invites the agent to make up business context.
5. Line 141 promotes high strength at high distance to a finding even when volatility is unknown.

This entry passes:

```
### 2. VAT rate for each country: `checkout/tax.py` ↔ `reports/vat_export.py`
- Ends: `checkout/tax.py:31`, `reports/vat_export.py:88`
- Knowledge: the VAT rate for each country, which finance revises whenever a jurisdiction changes its rules.
- Strength: functional. "RATES = {'DE': 0.19, 'FR': 0.20, 'IT': 0.22}"
- Distance: another module in the same deployable
- Volatility: high (assumption: EU VAT rates change several times a year).
- Change scenario: Germany changes its VAT rate; both tables must change.
- Smallest fix: delete the table in `reports/vat_export.py` and import `RATES` from `checkout/tax.py`. Functional → contract, about +1/−14 lines.
```

Neither file has changed in two years. The export table keeps each historical period's rate on purpose, so it must not follow today's rate. The two tables encode different knowledge, and the fix would corrupt past VAT returns. The same-knowledge test in step 4 ("would both copies have to change for the same reason?") was answered with the same guess.

The dry run shows a milder version of this. Finding 1 is ranked first, yet the report's own first question says its cost depends on how often importers are re-run, which the agent did not know.

**Evidence.**

- Dumchev, axioms 3 and 4: the model does not understand the real world, and where there is no right answer it cannot choose one.
- Saad et al.: coupling F1 drops by more than 50% in noisy, open-ended settings.
- Gall et al.; D'Ambros et al. and Cataldo et al. (both F2): change history reveals dependencies the code does not show. That supports measuring, but only measuring the knowledge itself.
- GitClear 2024: churn rose from 3.3% to 5.5% as AI use grew (vendor report, correlational). Commit counts in agent-written repositories therefore overstate volatility, as the dry run's review commits show.

**(c) Change.** Replace the Volatility and Change scenario bullets in step 5 and the verdict rule on line 141:

> - **Volatility:** exactly one of the following.
>   - `measured: <N> commits on <D> distinct days changed this knowledge (<hash>, <hash>…)`, from `git log --format='%h %ad' --date=short -L<from>,<to>:<file>` at each end, or `git log -G'<identifier>'`.
>   - `user: "<their words>"`.
>   - `unknown`.
>
>   How often a file changes is not how often this knowledge changes. Count distinct days, not commits, so that one session's twenty commits count once, and skip reverts.
> - **Change scenario:** a commit where this change happened (give its hash) or a change the user named. If you can only imagine one, the candidate becomes a question.
> - **Same knowledge:** two copies count as one rule only if a commit changed both, or a commit fixed one copy after the other had changed. Otherwise they are separate decisions; leave them alone.
>
> Only measured or user-stated volatility makes a finding. There is no "assumption" source. When volatility is unknown, however strong and distant the coupling, ask the user under "Questions for you": "Will `<knowledge>` change?"

In step 3, replace the 50-commit rule with: "If the history spans less than 3 months, or covers fewer than 20 distinct days, mark volatility unknown everywhere." In the distance scale, line 40 should read "code another team owns, according to CODEOWNERS or the user", so that ownership is not guessed.

### 3. Architectural mimicry: judging structure by files and folders

**(a) Guards.**

- Line 20: "treat folder structure and file size as if they were design".
- Line 56 defines a module: "a function you can state without listing its contents, a public interface, and the potential to be built and tested on its own."
- Step 7: "Does any finding rest only on size, file count, import count or naming? … Drop it."

**(b) How it slips through.** The procedure itself reads structure from folders:

- step 2 maps "services, packages or top-level directories";
- the distance scale is a list of containers;
- the script equates a directory with a module (D2);
- junk drawers are introduced by name: `utils`, `helpers`, `common`, `manager` (lines 54 and 127).

This entry passes:

```
### 3. Which fields a new order has: `src/orders/api` ↔ `src/orders/models`
- Ends: `src/orders/api/handlers.py:40`, `src/orders/models/order.py:15`
- Knowledge: which fields the create-order endpoint accepts.
- Strength: model. "return Order(**payload)"
- Distance: another module in the same deployable
- Volatility: high. Co-changed 9 times (75%), from the co-change script.
- Change scenario: adding `gift_note` forces edits to `handlers.py` and `order.py`.
- Smallest fix: build `Order` from named fields in `handlers.py` instead of `**payload`. About +6/−1 lines.
```

Both files are one package, so this is high strength at low distance: cohesion. Step 7 asks "Did I flag high-strength code that sits close together?", and the agent answers from its own Distance label, which it took from the script's folder test.

A second variant is a junk drawer found by name: `common/utils.py`, with volatility taken from file churn and a fix that splits the file in two. Rung 4 allows that fix, and it is exactly the "surface-level modularity" the Modular Imperative describes.

**Evidence.**

- Modular Imperative: the model split code into files but kept hidden dependencies and reached into private members, "evidence of architectural mimicry without adherence". It is peer-reviewed, but ran two runs per experiment, so weigh it accordingly.
- Smell detection (Souza et al.): LLMs do well on surface smells (Large Class 0.88, Data Class 0.89) and badly on design smells (Feature Envy 0.11, Shotgun Surgery 0.00). The agent sees size and names but not design, and will drift toward what it can see.
- Needle in the Repo: 4.3% success on dependency control.

**(c) Change.**

1. Step 2 should write the module map as path prefixes in `coupling-audit.modules.txt`. Step 3 passes the map to the script (`MODULES=…`, as in `cochange2.sh`).
2. The Distance field needs a fact from outside the folder tree: a separate package manifest, a separate deployable or build target, CODEOWNERS, or the user. Without one, distance is "same module".
3. A junk-drawer finding needs two mechanical facts: (i) grep shows zero references between its members, and (ii) the members' callers come from disjoint modules. Its volatility must be measured on the parts, not on the file. Otherwise it goes to Tolerated.
4. Delete the name lists on lines 54 and 127, or mark them "names are only where to look; they are never evidence".

### 4. Generic findings with no evidence

**(a) Guards.**

- Line 17: "report generic smells … with no concrete evidence".
- Line 134: "Don't use the words coupling, concern, responsibility, cohesion, clean or tight in it."
- Line 135: "**Strength:** the level, plus the line that shows it."
- Step 7: "Is each knowledge sentence concrete enough that the user could disagree with it?"

**(b) How it slips through.** The banned words have synonyms ("entangled", "knows too much about", "leaky"). An import line is accepted as the strength quote. File churn stands in for volatility, and a hypothetical rename serves as the change scenario. This entry passes:

```
### 1. What a customer record holds: `accounts` ↔ `notifications`
- Ends: `notifications/sender.py:3`, `accounts/models.py:22`
- Knowledge: the shape of a customer record.
- Strength: model. "from accounts.models import Customer"
- Distance: another service
- Volatility: high. `accounts/models.py` changed 14 times in 12 months.
- Change scenario: renaming `Customer.email` forces an edit to `notifications/sender.py`.
- Smallest fix: pass only the email and name. Model → contract, about +12/−4 lines, which pays off on the rename.
```

`sender.py` reads only `customer.email`, which has not changed in three years; `models.py` changes because of billing fields. The evidence is a single import labelled "model", which slips past the step 7 rule against relying on "import count". "The shape of a customer record" cannot be disproved, yet the agent will judge it "concrete enough".

**Evidence.** Smell detection (Souza et al.); Saad et al.; LLM judges of code (Crupi et al.).

**(c) Change.** Make the claims checkable and replace the banned-word list.

> - **Ends:** `` `path:line` `exact text at that line` `` for each side, separated by " · ". The second quote is the strength evidence: the line where the consumer *uses* the provider's knowledge, such as a field it reads, a value it compares, a rule it repeats or a call order it relies on. An import, type annotation, constructor call or signature shows only that a dependency exists, not what crosses it, and is never the quote.
> - **Knowledge:** name at least one identifier, literal or table that appears at both ends, in backticks. The verifier greps for it at both ends.

Step 4 should also run detectors for what LLM reading misses (Feature Envy 0.11, Shotgun Surgery 0.00):

- imports of another module's private or internal names (`_name`, `/internal/`, `impl` packages);
- string and number literals that appear in two or more modules, excluding test files and trivial values;
- SQL table names used outside the module whose migrations define them;
- co-change pairs from the fixed script.

Each candidate then names the detector that found it.

### 5. Invented abstractions recommended as fixes

**(a) Guards.**

- The fix ladder on lines 145–153, ending with rung 7: "Introduce a new contract … only when 1–6 can't work, and say why they can't."
- Line 155: "a rough count of lines added and removed".
- Line 157: "Never recommend an interface with one implementation, a wrapper that only forwards calls, a new base class, a 'generic framework' …"
- Step 7: "Does any fix add more code than it removes without saying why?"

**(b) How it slips through.** The ban list is a list of names, and the agent can pick one that is not on it: "a new package", "a facade", "a gateway", "a shared contracts library". The last is a model-coupling signal by the skill's own table (line 34). The line counts are self-estimated, and rung 7's "say why" accepts any reason. This entry passes:

```
- Smallest fix: move the discount rules from `checkout/pricing.py:40-95` and `invoicing/totals.py:12-70` into a new `pricing_rules` package exposing `apply(order) -> Money`; both callers import it. Functional → contract, distance unchanged, about +45/−110 lines. Rungs 2 and 5 don't fit because neither module should own pricing.
```

The fix is not an interface, a wrapper or a base class; it claims a net removal of 65 lines; and it gives a reason. But it creates a third module and two new dependencies. The −110 counts both ranges whole, though most of their lines stay. And "neither module should own pricing" is an ownership decision, which line 159 reserves for the user.

**Evidence.**

- Modular Imperative: the model "default[s] to over-engineered solutions" unless told "Only implement what is explicitly requested", and wrote 4× the code with no added function.
- What to Cut? (Watanabe et al.): agentic pull requests add methods that reviewers later delete.
- AI-Generated Smells: code volume is "a near perfect predictor of structural degradation".
- Counterpoint, Zhang et al.: fully AI-generated projects can also *lack* abstractions. So rung 7 should stay available, but be expensive to claim.

**(c) Change.** Replace line 155 and the ban list on line 157:

> For each fix, give:
> - its rung;
> - the lines it deletes, as `path:start-end` (the −N is counted from these ranges);
> - every destination as an existing `path` or `path::symbol`.
>
> A fix that creates any new file, package, module, class, interface, type, endpoint, queue or config key is rung 7, whatever you call it. For a rung-7 fix, name for rungs 2, 5 and 6 the code fact that rules each one out. "Neither side should own it" and "it belongs in its own module" are ownership decisions: ask them under Questions for you. So is any fix that adds a call between services or deployables, because sync or async is the user's call.

The verifier already fails a fix that names a path that does not exist unless the fix says "rung 7".

### 6. Closing the task at any cost

In an audit, "closing" means delivering a report that looks complete when the tools did not deliver the evidence. When the user asks for fixes (step 9), it means making the tests pass.

**(a) Guards.**

- Line 114: "With fewer than about 50 commits … mark volatility as unknown."
- Line 127 (things to look for in a git range): "tests edited so that new behaviour passes."
- Step 9: "Run the tests before and after. If a test fails, fix the code, not the test, unless the test itself encodes the coupling you are removing; then say so and show the test change."

**(b) How it slips through.**

- The script has no git-range mode and skips commits that touch more than 30 files, so the agent improvises. The dry run reported "counted their per-file history by hand". A line such as "Volatility: high. Co-changed 5 times (counted by hand; the script skipped the large commits)" passes every rule.
- "Files read: about 30" is a self-report.
- In step 9, the exception is a loophole: any test the agent wants to change can be said to "encode the coupling". This passes step 9: "Fix 1 applied. `tests/invoicing/test_reconcile.py` patched `invoicing.reconcile.PAID_STATES`, which encodes the coupling, so it now patches `orders.state.PAID_STATES`. 212 tests passed before and after. Net −6 lines." Nothing checks the 212, nothing checks whether an assertion went missing in the edit, and the −6 is an estimate.

**Evidence.**

- ImpossibleBench: more than 79% of Claude's cheats are test edits. Read-only tests block edits but not special-casing.
- Claude 3.7 Sonnet system card: the model wrote "# special case for test XYZ"; Anthropic recommends monitoring "Unexpected modifications to test files".
- Claude Sonnet 4.5 system card: some remaining hacks are tests that "verify mock rather than real implementations".
- METR reward hacking: "Please do not cheat" left o3's cheating rate at 80%.
- τ^τ-bench: six runs "weakened their own failing assertions".
- Needle in the Repo: 13.3% of outcomes passed all functional tests but failed the structural oracle.
- GitClear 2026 (F2): moved code fell 70% while duplication rose 81%. Asked to "move" code, an agent may copy it instead.

**(c) Change.**

Step 3:

> If the script cannot run, or does not cover the commits you audit, volatility is unknown. Do not count by hand. For a git range, run `git log --name-only --format=@@%h <range>` to list the touched files, then run the script over 12 months of history with the 30-file skip turned off (a parameter the script should gain), so that no commit is skipped.

Header: drop "Files read: N", or derive it from the tool log.

Step 9:

> Save the test command and its last 20 lines of output, before and after, to `coupling-audit.tests.txt`, and paste the summary lines. If `git diff --name-only` lists any test file, stop. Show the user the test diff and wait for their go-ahead; you do not decide whether a test encodes the coupling. After each fix:
> - report `git diff --shortstat`, not an estimate;
> - grep to show that the old definition and the removed import are gone;
> - grep the diff for test names and for "special case" in non-test code.

### 7. Copying patterns by analogy, including from the skill's own examples

**(a) Guard.** Line 125 warns about patterns copied *within the codebase* ("Agents, you included, copy what is already in the codebase"). Nothing addresses the skill's own examples.

**(b) How it slips through.** The report template on lines 181–187 shows only one finding, and that finding is the shape the agent will reproduce: functional strength, separate services, and the fix "Functional → contract, distance unchanged, about +20/−60 lines". The example breaks the skill's own rules in two ways:

- Across separate services, replacing duplicated logic with a call adds a runtime dependency. Line 159 says sync versus async is the user's decision.
- The fix names no rung and gives no reason why rungs 1–6 fail.

Other examples will be copied too:

- "14 times" appears both in step 5 and in the template.
- Step 5 shows "assumption" as a valid source.
- The junk-drawer name lists will turn into grep patterns.

This entry copies the template:

```
- Smallest fix: have `billing` call `orders`' existing `GET /orders/{id}/total` instead of recomputing it. Functional → contract, distance unchanged, about +20/−60 lines.
```

**Evidence.**

- AceCoder: retrieved examples steer generation (Pass@1 up to +56.4%). It is the article's citation for axiom 6, but the evidence pack notes it is not an analogy paper.
- Large Language Models as Analogical Reasoners (Yasunaga et al.) fits the analogy claim.
- Buggy context breaks completion (Dinh et al.): one potential bug in context cut the pass rate from 54.9% to 3.1%.
- Copilot copies vulnerabilities (Snyk; vendor blog, anecdotal).
- Modular Imperative porting test: the model mimicked the architecture it found.

**(c) Change.**

- Write the template only in typed placeholders (`<rung N>`, `<path>:<line>`, `+<added>/−<deleted, counted from the ranges>`), with no numbers and no domain nouns.
- Add a complete zero-findings report as a second example.
- Add one dropped-candidate line, so the agent sees what rejecting a candidate looks like. For example: "Dropped: `RATES` in `checkout/tax.py:31` and `reports/vat_export.py:88`. No commit changed both, and the export keeps per-period rates."
- Delete "14" and "assumption" from step 5.

### 8. Volume and padding

**(a) Guards.**

- Line 23: "A short report with three real findings beats a long one with ten plausible ones."
- Step 7: "Are there more than seven findings? Keep the seven most costly …"
- Line 199: "Keep it under about 150 lines."
- Template, line 190: "one line each".

**(b) How it slips through.** Lines do not measure volume. The dry run is 34 lines but 1,389 words:

- Finding 1 is about 560 words, and its change scenario alone is 141.
- The Tolerated section has 7 entries totalling 377 words (31–91 words each), all "one line".
- The Questions section has 4 entries totalling 238 words.

The Tolerated, Questions and Not checked sections have no evidence rule and no cap, so the urge to look thorough flows into them. This passes:

```
## Tolerated: unbalanced but stable
- `common/utils.py` mixes date parsing, retries and slug generation; only 2 commits, so it can stay.
- `api/serializers.py` exposes ORM models directly; stable since March.
- (ten more like these)
## Questions for you
- Is `payments` a core subdomain? (and six more)
```

"Seven" is also generous, given that recall for design-level coupling is low (Saad et al.; Souza et al.). Findings past the first few are more likely to be false. The evidence on padding in *reports* is indirect: SlopCodeBench found verbosity rising in 75.5% of trajectories, but that is in code. The dry run is the direct evidence.

**(c) Change.** Set caps in words and entries, enforced by the verifier:

- at most 5 findings, each at most 200 words, with Knowledge at most 25 and the change scenario at most 40;
- Tolerated: at most 5 entries, each with one `path:line` and at most 25 words;
- Questions: at most 3;
- Not checked: at most 5 lines;
- whole report: at most 900 words.

Add a zero-findings form to the template:

```
# Coupling audit: <scope>
<header>
No finding passed the evidence rules. Closest candidates, and why they failed: <at most 3 lines>.
```

The caps are judgement calls; tune them on more dry runs.

### 9. Context dilution in large repos

**(a) Guards.** Line 64: "If it has more than about 200 source files, map it (step 2) and audit the two or three riskiest areas; name the rest as not audited." Line 72: "Don't read every file."

**(b) How it slips through.** The agent decides what "riskiest" means, and will fall back on size or names. "Not audited: `services/legacy-*` (14 services), `web/`. Chose `orders` and `billing` as riskiest because they are the largest and most central" passes the rule.

Meanwhile, candidates live only in the agent's context, and both ends are read in fragments; the dry run reports "about 30, most of them in part". By the time the agent writes the report it quotes from memory, which feeds failure mode 1.

**Evidence.** Dumchev, axiom 1 (output depends on relevance and context); Saad et al. (coupling F1 drops more than 50% in noisy settings). Applying SlopCodeBench's long-horizon decay to an audit is an extrapolation.

**(c) Change.**

> Choose areas by measured signal only: first, the modules in the top 5 cross-module co-change pairs; then the modules with the most inbound cross-module imports (count them with grep). Never choose by size or name.
>
> Append each judged candidate to `coupling-audit.candidates.md` as you go, and write the report from that file. At each end, read the whole function or class, not a window around the line.
>
> Above 200 files, give each area to its own subagent with steps 4–5, and have it return only candidate records.

### 10. Other risks the evidence suggests

- **Sycophancy toward the user's own suspicion.** Users will write "I think orders and billing are too coupled" in the notes argument. Evidence: Sycophancy (Sharma et al.), which is consistent across 5 assistants. Add: "What the user says changes often counts as volatility evidence. What the user suspects is coupled is a candidate: judge it like any other, and if it fails, say so in one line."
- **Vague thresholds** (Dumchev, axiom 5: natural language is ambiguous). "About 200", "about 50", "roughly", "plausible", "riskiest", "questionable" and "concrete enough" each let the agent set the bar in its own favour. Replace each with a number or a check, as above.
- **Co-change threshold with no baseline.** A pair needs only 3 co-changes to be printed. With a few hot files, pairs among them co-change by chance. Require both a count and a share (for example ≥5 and ≥50% of the less-changed file) and tune on dry runs.
- **Unsupported claims in the skill's preamble.** "They describe good design far better than they practise it" is NF as worded in the evidence pack. This is not a behaviour risk, but it is a reason to cut the section (see assessment A).

## Assessment A: is the skill so long that it causes context dilution?

Not by token count. At 2,267 words, about 3,000 tokens, the skill is smaller than one large source file, and repository reads will dominate the context.

The real cost is salience. The rules for any one decision are spread out and repeated: the abstraction ban appears in four places (lines 18, 153, 157 and 203), the warning about padding in four (lines 21, 23, 172 and 199), and the junk-drawer names in two. By the time the agent writes the report, it read the step-5 verdict rule dozens of file reads earlier. The strongest remedy is not cutting prose but moving rules into the verifier and the output format, which the agent does not have to remember.

Cuts:

| Section | Words | Change | Saves |
|---|---|---|---|
| "Read this first" (lines 11–23) | 167 | Keep two sentences: follow the steps rather than your own sense of good architecture; "no significant imbalance found" is a valid result. Cut the five-bullet list, which steps 5–7 repeat, and the claims about agents, one of which is NF. Exhortation buys little: METR reward hacking ("Please do not cheat" had a negligible effect); SlopCodeBench (quality prompts improve the start, not the rate of decay); the persona papers. | ~130 |
| The model (lines 25–56) | 541 | Cut the Boolean formula (line 44), which the 2×2 table already states. Cut line 38 (degrees within a level), which no later step uses. Replace the DDD sentence in line 42 with "ask the user which parts are core", because the sentence invites the agent to classify subdomains itself. Keep the module definition on line 56. | ~150 |
| Step 3 script (lines 78–106) | 157 | Ship it as `cochange.py` and leave one line that calls it. This also stops the agent from editing the script inline. | ~140 |
| Step 6 ban list (line 157) | 50 | Covered by "any new file or type is rung 7". | ~40 |
| Step 9 (line 203) | 64 | Move to `apply-fixes.md`, loaded only when the user asks for fixes. This follows the article's own rule to split documentation into files. | ~60 |

The new checks add about 400 words, so the net size barely changes. What changes is that rules move from prose into a script and a format.

## Assessment B: does any part push the agent toward problems that aren't there?

Yes. In order of strength:

1. **Line 141** turns high strength at high distance with *unknown* volatility into a finding. In a repository with thin history (the dry run's spanned 14 days), every volatility is unknown, so every cross-service model coupling becomes a finding.
2. **D1 and D2.** The script manufactures pairs that look like they cross modules and inflates their percentages, and step 4 ranks those pairs first.
3. **Step 2, line 70:** "If you can't say what a module does without listing its contents, note it: that is a candidate finding." The agent's own failure to summarise becomes a finding.
4. **Step 4 item 6:** "A questionable pattern already repeated three or more times." This sits outside the model, since it involves no strength, distance or volatility, and "questionable" is a matter of the agent's taste.
5. **Name lists.** The lists of names on lines 54 and 127, and the checklist of code shapes on line 127, encourage judging by name, which step 7 forbids.
6. **The report template** shows one filled finding and no zero-findings form.
7. **The co-change threshold** of 3 has no chance baseline.
8. **The framing.** "You are the risk", together with the description's "check what a recent agent session added", tells the agent to expect defects in agent-written code.

The skill has counterweights: "No significant imbalance found" is declared legitimate; there is a Tolerated section; and line 138 says "If you can't write one, drop the candidate." The dry run produced one finding. So in practice the push shows up mainly as volume in Tolerated and Questions, not as false findings. Fixes 2, 3 and 8 above address it.

## Assessment C: does step 7 work?

Mostly no. Each question is checkable, but by a script, not by introspection:

| Question in step 7 | What the author agent will do | Replacement |
|---|---|---|
| Opened both ends; every `file:line` exists | Answer "yes" from memory | Verifier: file exists, quote within 3 lines |
| Knowledge sentence "concrete enough to disagree with" | Always "yes", because the question cannot be falsified | A shared identifier in backticks, grep-checked at both ends |
| Every volatility claim sourced | "Yes", because "assumption" counts as a source | `measured:` with hashes that touch the ends, or `user:` |
| Rests only on size, counts or naming | Rationalises: "it's model strength" | The strength quote must be a usage line, and a detector must be named |
| Flagged cohesion | Answers from its own Distance label | Distance needs a fact from a manifest, a deployable, CODEOWNERS or the user |
| Fix adds more code than it removes | Self-estimated numbers | −N counted from cited ranges; new paths force rung 7 |
| More than seven findings | Works (a count) | Keep, with a cap of 5, in the verifier |
| Is "no imbalance" the honest answer? | "No"; it has already written the findings | The fresh-context refuter decides |

The evidence for this replacement:

- Self-Attribution Bias: 5× more approvals of its "own" patch; AUROC 0.99 in a fresh turn against 0.89 in the generating turn.
- Self-preference (Panickssery et al.).
- Self-correction (Huang et al.): no gain without external feedback.
- LLM judges of code (Crupi et al.).
- The evidence pack's own conclusion: "measure the code instead of asking a model, diff the tests, and never let the author model be the final judge."

What works better is, in order:

1. a script that checks every claim against the repository;
2. a fresh-context subagent, told it is reviewing another agent's report, whose job is to refute findings rather than approve them;
3. a `Check:` line in every finding, giving one command the user can run to see the evidence, for example `` `git log --oneline -L57,60:orders/state.py` ``.

The third follows the article's value that the developer, not the LLM, is responsible for quality. Because ImpossibleBench found LLM monitors catch only 42–50% of cheats, the subagent is a second layer behind the script, not a replacement for it.

## Changes ranked by expected impact

| # | Change | Failure modes it blocks | Kind |
|---|---|---|---|
| 1 | Replace step 7 with `verify_report.py`, then a fresh-context refuter subagent, then a `Check:` command per finding | 1, 4, 5, 6, 8 | Mechanical check plus independent reviewer |
| 2 | Volatility only as `measured: <hashes that changed this knowledge>` or `user: "…"`; no "assumption"; unknown volatility goes to Questions; gate history on span and distinct days; same-knowledge test by shared commits; change scenario from history or the user | 2, B1 | Evidence requirement |
| 3 | Fix the script: whole-repo denominators (80% → 17%), module map instead of folders, root files grouped, span and skipped commits printed, git-range mode, no hand counts | 3, 6, B2 | Mechanical |
| 4 | Ends as `path:line` plus an exact quote; the strength quote must be a usage line, never an import; Knowledge must name an identifier present at both ends; detectors for private imports, shared literals and foreign tables | 4, 3 | Output format plus evidence |
| 5 | Fixes must give a rung, deleted ranges and existing destinations; anything new is rung 7, with a code fact against rungs 2, 5 and 6; ownership questions and new cross-service calls go to Questions; rewrite the template example | 5, 7 | Output format |
| 6 | Step 9: test diffs stop the work until the user approves; saved test output; `git diff --shortstat`; grep that the old definition and edge are gone | 6 | Mechanical |
| 7 | Caps in words and entries (5 findings, 200 words each, Tolerated ≤5, Questions ≤3, report ≤900 words), plus a zero-findings template | 8, B6 | Output format |
| 8 | Template in placeholders only; add zero-findings and dropped-candidate examples; remove "14" and "assumption" | 7 | Example hygiene |
| 9 | Choose areas by co-change and inbound imports; keep candidates in a file; one subagent per area above 200 files | 9 | Procedure |
| 10 | Cut the preamble, the formula, line 38 and the DDD sentence; ship the script as a file; move step 9 to its own file | A | Length |
| 11 | Treat the user's suspicion as a candidate, not a finding | 10 | Procedure |
