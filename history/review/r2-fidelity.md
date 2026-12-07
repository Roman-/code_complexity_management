# Review r2: how faithfully coupling-audit v1 turns its two sources into practice

Read: both sources in full, then `skill-v1/SKILL.md`. To see how the step-3 output reads in practice, I also ran the step-3 `cochange` function on a local repository: 691 commits, a Python backend and a TypeScript frontend. I cite the results in 1.1 and 3.4.

**What to keep.** These parts are faithful and useful:
- the four strength levels and the formula;
- the step 4.4 test ("would both copies have to change for the same reason?"), which joins Khononov's "wireless" duplicated rule with Dumchev's "duplication sometimes simplifies";
- the "fix the code, not the test" rule, taken from the ττ-Bench finding;
- the list of decisions that belong to the user;
- the banned-words rule for the knowledge sentence;
- "no significant imbalance found" as a legitimate result.

Each point below gives a severity and a suggested change to the skill's text.

---

## 1. Misrepresentation

### 1.1 Volatility becomes past churn, and one git signal counts twice (high)

**Source.** Khononov: "**Volatility** is how often the components are *expected* to change." He also says "how frequently our components are expected to change", and he estimates it from the business: "The one I prefer ... is DDD's subdomains." He warns that past change is partly caused by the design: "poor design can make even a supporting subdomain quite volatile, when business-wise it shouldn't change that often."

**Skill.** "Take it from evidence: the git history (step 3) and what the user tells you." Step 3 says: "Files in different modules that keep changing together are the best evidence of hidden functional or model coupling you'll get. It is measured, not inferred." and "Churn is your volatility evidence." Step 5 accepts "co-changed 9 times with X" as a source of volatility. The report template says "Volatility: high. Co-changed 14 times in 12 months."

**Problem.** When strength and distance are out of balance, changes cascade, and that is what co-change measures. In the skill, one co-change count:
- picks the candidate (step 4.1);
- is called the best evidence of its strength (step 3);
- can be cited as its volatility (step 5 and the template).

So a pair found through co-change is close to guaranteed to end as "unbalanced and volatile". Khononov keeps the three dimensions independent; here they collapse into one signal.

On the test repo, the top cross-deployable pair was the backend API module and the frontend's API client: 11 co-changes, 73%. That is what adding features over a contract looks like. The backend `main.py` also co-changed 8 times with the frontend `styles.css`, and those files share no knowledge: these are feature commits that touch the whole stack.

**Change.** In "Volatility", replace "Take it from evidence: the git history (step 3) and what the user tells you." with:

> "Volatility is expected future change, a business judgement. Use these sources in order: what the user says; the subdomain (core, supporting, generic or frozen) that the user or the project docs assign; and only then each end's own churn, labelled 'proxy'. The coupling you are judging can itself raise churn (Khononov: poor design makes even supporting subdomains volatile). So never cite a pair's co-change count as that pair's volatility."

In step 3, replace "the best evidence of hidden functional or model coupling you'll get. It is measured, not inferred." with:

> "the best pointer to where to look. The co-change is measured; the coupling behind it is not. A feature that extends a contract changes both ends too. Confirm strength only by opening both ends (step 5)."

In the template, replace the volatility line with "Volatility: high (user: pricing is core); proxy: `orders.py` changed 14 times".

### 1.2 "Fix it if large or volatile" contradicts the source's own utils example (medium)

**Source.** Khononov: "For something like a legacy system, or that utils namespace, or helper objects that are just a bunch of string operations that hopefully won't change very often, it's okay to tolerate some complexity by putting them together." The cost comes when "your future self will have to change one of them". The formula, `(strength XOR distance) OR NOT volatility`, excuses any cell when volatility is low.

**Skill.** The balance table says "Junk drawer: fix it if large or volatile".

**Problem.** A large but stable `utils` file is exactly Khononov's tolerated case. Size does matter ("if we only had two modules ... who cares?"), but only together with change.

**Change.** In the table, write "Junk drawer: fix it if it is large *and* its members change". At the end of the second "Two consequences" bullet, add: "A large `utils` nobody edits can stay; list it under Tolerated."

### 1.3 The claims about agent-written code go further than Dumchev's (medium)

**Source.** Dumchev hedges: "I lean toward the view that LLMs still neither understand complexity nor avoid it. This view rests mostly on my reviews of code written by agents, and to a lesser degree on the available research. The research counts for less because the studies are 'old' and measure things adjacent to complexity." What is actually measured is SlopCodeBench: "2.3 times more lines of code ... degrade about six times faster on verbosity growth and structural erosion". The invented abstractions come from his own reviews. He also says "duplication sometimes simplifies" and that "the curve can shift to the left as language models improve."

**Skill.** "Measured over many repositories, agent-written code grows longer, duplicates more, erodes structurally faster than human code, and gains abstractions nobody asked for."

**Problem.**
- "Duplicates more" is in neither source.
- "Measured over many repositories" turns one long-horizon benchmark plus one author's reviews into a broad measurement.
- The skill drops two items from Dumchev's own list, "create hidden dependencies, use state where none is needed". These are the two closest to coupling.
- In git-range mode the overstatement primes the agent to find defects, which works against the skill's own "no significant imbalance found".

**Change.** Replace the sentence with:

> "A benchmark and one experienced reviewer (Dumchev, hedged, and models are improving) find that agent-written code grows longer and erodes faster. Agents create hidden dependencies, keep state where none is needed, and invent abstractions nobody asked for. They split code into tidy files while the parts stay entangled underneath, and they describe good design better than they practise it. This tells you where to look, not what you will find."

### 1.4 Details from the book that the provided source lacks; one is used two ways (low)

**Source.** The transcript says only that functional coupling covers "control, external and common coupling", and that connascence "grades the degree inside each level".

**Skill.** It adds "Ownership adds distance", "'call A before B' protocols" and a "shared 'common models' library". These are consistent with the book and can stay. But "required call order" plays two roles:
- a Functional signal, which sets the level;
- part of "Within a level, ... required call order make the coupling worse", which sets the degree.

The agent can use either role to push a call up or down.

**Change.** Remove "required call order" from the within-level sentence and add the source: "(connascence: position and meaning are worse than name and type)".

---

## 2. Omissions

### 2.1 The change scenario misses half of Khononov's definition of modularity (medium)

**Source.** Khononov: "the goal of modularity boils down to where to change, and what effect my change will have on the rest of the system. I don't want to be surprised." He describes the failure: "you deploy to production and a month later discover that something else happened." Dumchev links understanding the code to reliability: "we cannot guarantee TTM and SLA ... if we do not understand the code."

**Skill.** The scenario covers only where to change: "one concrete, plausible change and the files it would force you to touch."

**Change.** In step 5:

> "Change scenario: one change, the files it forces you to touch, and what fails if you miss one of them: a compile error, a failing test, or nothing until production."

Add a template line: "If one end is missed: <what breaks, and what catches it>". This also gives the ranking rule in 5.3: silent failures first.

### 2.2 Co-change with no import between the files is the "wireless" coupling the audit most needs (medium)

**Source.** Khononov describes two components "not aware of each other" that implement the same rule, "integrated wirelessly ... one of them will be changed for sure. For the second one, the question is when."

**Skill.** It already has both signals, co-change (step 3) and the import grep (step 2), but never compares them.

**Problem.** If one end of a co-changing pair imports or calls the other, the coupling is visible in the code. If neither does, the pair either duplicates knowledge, follows an unwritten protocol, or is a feature slice over a contract (see 1.1).

**Change.** Add to step 4, item 1:

> "For each pair, check whether one end imports or calls the other. If neither does, first look for the shared knowledge: a duplicated rule, a shared format or schema, an assumed order. Nobody can see this coupling by reading the code."

### 2.3 Dumchev's positive rule is missing: point at good code that already exists (medium)

**Source.** Dumchev: "What you can add are examples of good abstractions from code that already exists (axioms 5 and 6)." Agents "will find it easier to keep to architectural patterns modelled on what is already written."

**Skill.** It uses axiom 6 only defensively: step 4.6 counts copies of bad patterns. Its fixes come from a generic catalogue ("a DTO, an interface, an anti-corruption layer, an event").

**Change.**
- Step 2: "Note one or two boundaries that are already well balanced; cite them in fixes."
- Step 6: "If the repo already handles the same situation well somewhere, name it (`file:line`) as the model for the fix. Copy a local pattern rather than introduce a textbook one."

### 2.4 git cannot see volatility outside the repo (low)

**Source.** Khononov on generic subdomains: "Will that generic solution change? It might — there will be security fixes, new versions — so there's some volatility".

**Problem.** The skill counts monkeypatching and private imports as intrusive coupling, but it takes volatility only from this repo's git. Intrusive coupling to a third-party package therefore reads as "unchanged in 12 months".

**Change.** Add to Volatility: "Code you don't own (packages, vendored code, external APIs) changes on someone else's schedule, and git here won't show it. Treat intrusive coupling to it as volatile unless the version is pinned and the user says upgrades are rare." Add "a third-party package or API" to the far end of the distance scale.

### 2.5 The third module criterion is stated but never applied (low)

**Source.** Khononov: if a module can't be "compiled, deployed or tested independently of some other things ... they should probably be treated as one boundary, one module."

**Problem.** Step 2 checks only the first criterion.

**Change.** Add to step 2: "Note modules that can't be built or tested without another one, for example because of circular imports or tests that reach into the other module's internals. Their boundary exists in name only: judge the pair's distance as one module."

### 2.6 Shared mutable state is missing from the signals (low)

**Source.** Khononov maps structured design's "common coupling" (shared global data) to functional coupling. Dumchev says agents "use state where none is needed", and Hickey's table, which Dumchev reproduces, puts "State, objects" on the complex side.

**Change.** Add to the Functional row's signals: "mutable globals, singletons or caches written by one module and read by another".

### 2.7 Tests are consumers too (low)

**Source.** Dumchev links to his section "Banning refactoring with an abundance of unit tests".

**Problem.** The noise regex drops test files from co-change, so tests that import internals stay invisible. Yet every fix that moves those internals must also rewrite those tests.

**Change.** In step 6's "For each fix state" list, add: "how many tests import the internals you would move."

---

## 3. Overreach

### 3.1 "A file nobody has touched in a year is low volatility, whatever it looks like." (medium)

**Problem.** Khononov's volatility is a prediction; this line makes it a rule. It fails in three common cases:
- a file younger than the window;
- a core rule that was stable this year but is on the roadmap;
- a module nobody dares to touch while workarounds pile up elsewhere: the churn lands on the workarounds, not on the module.

The 50-commit threshold also applies to the whole window, not to each file's age.

**Change.** Replace the line with:

> "A file unchanged in the window is probably low volatility. Mark it unknown if it is younger than the window or the user calls it core. If code around it keeps changing to work around it, ask the user."

### 3.2 The "Never recommend" list contradicts fix 7 and Khononov's contract level (medium)

**Skill.** Step 6 says: "Never recommend an interface with one implementation, a wrapper that only forwards calls, ..." Two lines earlier, fix 7 says: "Introduce a new contract (a DTO, an interface, an anti-corruption layer, an event)".

**Problem.**
- A new interface at a boundary nearly always has one implementation, and an anti-corruption layer is a wrapper. The skill forbids what fix 7 prescribes.
- Moving from intrusive or model coupling to contract coupling is Khononov's main remedy at distance ("If all your modules know about each other is integration contracts, awesome").
- Dumchev objects to abstractions "where none were called for", not to contracts where distance calls for them.

**Change.** Replace "Never recommend an interface with one implementation, a wrapper that only forwards calls, a new base class, a "generic framework" for something used once" with:

> "Don't recommend an interface, wrapper, base class or framework unless it lowers strength across a far boundary (another deployable, team or repo), and say which level it moves from and to. An interface with one implementation inside one package, or a wrapper that passes calls through unchanged, never qualifies."

Keep the rest of the sentence, from "an event bus between two things that must change together" on, unchanged; that part is faithful.

### 3.3 Lines of code decide the order of fixes (medium)

**Source.** Dumchev does say "every feature is paid for in complexity and in volume of code". But he lists "lines of code" among the metrics that "measure things adjacent to complexity", and he asks of combining metrics: "Invent a weight for each metric?"

**Skill.** "Prefer these in order. Earlier ones add less code", plus "a rough count of lines added and removed" for each fix and "about +20/−60 lines" in the template.

**Problem.**
- Fix 3, "Merge modules that always change together", ranks above fix 6, "Narrow what crosses the boundary". Yet merging two deployables is the biggest change on the list.
- Before writing any fix, the agent can only invent line counts. That is false precision (see 5.4).

**Change.** Write "Prefer these in order: earlier ones are smaller, easier to undo, and stay inside one module." For each fix, ask for "files touched, and whether it crosses a deployable or team boundary" instead of line counts. Keep net lines only in step 9, where they are measured.

### 3.4 The co-change script treats any two directories as two modules (medium)

**Problem.** The skill warns against treating "folder structure and file size as if they were design". Yet the script lists "files in different directories" using `a.rsplit("/", 1)[0] != b.rsplit("/", 1)[0]`, which compares only parent directories. On the test repo:
- 5 of the top 10 pairs were siblings inside one frontend app (`pages/`, `map/`, `styles.css`).
- Files at the repo root always compare as different, because `"setup.py".rsplit("/",1)[0]` returns the file name itself.
- Commits touching more than 30 files are skipped. That was 173 of 691 commits (25%), and agent sessions often make such commits.

**Change.**
- Pass the module prefixes from step 2 as arguments, for example `cochange . 12.months backend/ frontend/src/ tools/`.
- Report module pairs before file pairs.
- Add to the text: "Different directories are not different modules; use the module list from step 2."
- Put the number of skipped large commits in the report header.

### 3.5 "High strength at low distance is the goal" (low)

**Source.** Khononov offers this as the answer when knowledge can't be reduced ("what if ... we can't minimize the knowledge? ... we bring the modules close to each other"). His general rule is "Minimize the knowledge and you minimize cascading changes."

**Change.** Write "High strength at low distance is balanced, not a defect."

---

## 4. Dumchev's values and principles

### 4.1 The user's knowledge arrives only after the verdicts (high)

**Source.** Dumchev: "The developer, not the LLM, is responsible for the quality". "Architecture decisions are made by the developer." Axiom 4: "Where there are no right answers, an LLM cannot make the right choice."

**Skill.** It knows the agent can't judge volatility: "You cannot learn this by reading code, because you don't know the business." But the user's knowledge enters only through an optional argument ("[notes on what changes often]") and through "Questions for you" at the end. By then the agent has already chosen:
- the level of module to judge;
- "the two or three riskiest areas";
- every volatility;
- every verdict.

It also never reads the places where teams write down intent.

**Change.** Insert a step 3a:

> "Check in once. If the user is present and gave no notes, show the module map and the churn summary in under 20 lines. Ask which areas are core, supporting, generic or frozen; which module level to judge; and, in a large repo, which areas to audit. If no one is present, continue and label every churn-based volatility 'proxy'."

Add to step 2:

> "Before judging, read ADRs, AGENTS.md/CLAUDE.md, module READMEs and CODEOWNERS. They show which boundaries are deliberate, what the team expects to change, and who owns what (ownership is distance)."

### 4.2 Architecture decisions leak into the fix list (medium)

**Skill.** Step 6 says "service boundaries, splitting or merging deployables, queues or a database, sync or async ... Those are the user's." The fix list in the same step still offers:
- "Merge modules that always change together" (fix 3);
- "Move code" (fix 2), with no limit;
- "an anti-corruption layer, an event" (fix 7). Choosing an event means choosing sync versus async.

This matches Dumchev's own examples of developer decisions: "microservices or a monolith", "RabbitMQ or Postgres".

**Change.** Append to fixes 2, 3 and 7: "within one deployable. Across deployables, or when the fix means choosing sync or async, put it under Questions for you with the trade-off."

### 4.3 The skill reads no intent docs and records constraints vaguely (medium)

**Source.** Dumchev: "put the intent and the constraints in the spec, and then, as the feature is built, add a description of the pitfalls. The documentation should explain why ... It should not restate what the code does." He also describes module-level AGENTS.md files and pitfall docs, so that context stays relevant (axiom 1).

**Skill.** Fix 1: "Leave it and record the constraint in one comment or decision note, when volatility is low."

**Problem.** Step 5 makes only volatile items findings, so fix 1 can never apply to a finding. Its real home is the Tolerated list, which records no constraint at all.

**Change.** Remove fix 1 from the list. Make each Tolerated entry read: "<the shared knowledge>; why it can stay (with the volatility source); what change would turn it into a problem; where to record that (the module's AGENTS.md or an ADR, if the repo has them)." The reading half of this point is covered in 4.1.

### 4.4 The developer doesn't review between applied fixes (medium)

**Source.** Dumchev calls for "code review that is not done by agents alone" and says "Work in units you are able to comprehend."

**Skill.** Step 9: "Work one finding at a time, smallest first. ... Run the tests before and after." It never stops between findings and says nothing for code without tests.

**Change.** Replace with:

> "Apply one finding, show the diff and the test result, and wait for the user's go-ahead before the next. If no test covers the behaviour at both ends, say so and ask before changing anything. Don't write tests that pin the internals you're about to move; prefer tests at the boundary."

### 4.5 Units the user can comprehend: mostly met, but the level is guessed (low)

**What works.** The skill caps findings at seven and the report at about 150 lines, judges "at the level the user works at", and applies fixes one at a time.

**Problem.** The level is inferred from repo structure ("services, packages or top-level directories"). Dumchev ties the unit to the person: "a junior should work with lines and functions ... a senior with interfaces and modules". He also cites a study finding that an LLM "cannot adjust to a particular person's experience and predict what that person will find hard."

**Change.** Use argument-hint `[path | module | git-range] [level: services|packages|classes] [notes on what changes often]`. In step 2, write: "at the level the user names; if none, the coarsest level with more than one module in scope, and say which you chose."

---

## 5. Talking about complexity versus avoiding it (the six axioms)

### 5.1 The agent invents the change scenario that decides every finding (high; axioms 3 and 4)

**Skill.** "Change scenario: one concrete, plausible change and the files it would force you to touch. If you can't write one, drop the candidate."

**Problem.** The drop rule is good. But the agent can't judge what is plausible for the business: axiom 3 says "The model does not understand the real world at all." The scenario gates every finding, and the agent can always write one that sounds plausible. Khononov says complexity is knowable "only in retrospect", and git history is that retrospect.

**Change.** In step 5:

> "Change scenario: use a real one where you can, a commit (hash and subject) in which both ends changed for one requirement. If you must invent one, label it 'hypothetical'. A candidate resting only on a hypothetical scenario and proxy volatility goes under Questions for you, not Findings."

Add "Evidence: <commit hashes>" to the template.

### 5.2 High and low are never defined, so the XOR can be argued either way (high; axiom 5)

**Problem.** The formula is binary, but the skill's scales have four strength levels and six distance levels. It never says whether model coupling counts as high strength, or whether "another module in the same deployable" counts as far. Most monolith findings sit exactly there. The verdict then becomes a judgement in vague natural language, which the agent can bend toward its first impression: talking about complexity instead of measuring it. The podcast gives no cut either ("if they have opposing values — one high, the other low"), so the skill must supply one.

**Change.** After the balance table, add:

> "Strength: functional and intrusive are high, contract is low, model is high if that model changes often. Distance: up to the same package is low; another deployable or anything beyond is high. Another module in the same deployable is high only if different people own the two or they ship separately. State the call in each finding."

### 5.3 Ranking and choice of areas are left to judgement (medium; axiom 4)

**Problem.** "audit the two or three riskiest areas", "Keep the seven most costly" and "most costly first" all require business knowledge the agent lacks.

**Change.** Add:

> "Rank silent failures before loud ones (2.1), then by distance, then by number of real co-change commits. Choose areas from the user's check-in answer; otherwise take the modules with the most cross-module co-change. State this rule in the report header."

### 5.4 Fixes and report entries will be written by analogy (medium; axiom 6)

**Problem.** Without a local model to follow (2.3), the agent fills fixes from the generic catalogue in fix 7. That is the "architectural mimicry" Dumchev cites: files split neatly while the parts stay entangled. The template also contains concrete sample values ("Co-changed 14 times", "about +20/−60 lines", "separate services", "Functional → contract"), which the agent will tend to reproduce.

**Change.** Use placeholders only in the template, for example "<N> co-changes in <window> (commits: ...)". Add a required field "Model in this repo: <file:line or 'none found'>".

### 5.5 The same model checks its own work, and findings are slow for a human to verify (medium; axiom 5 and the talk-versus-avoid gap itself)

**Problem.** Step 7 asks "Did I open both ends?". A model can answer yes without having done it. Dumchev wants review "not done by agents alone". The defence is to make each finding checkable by the developer in a minute. The template quotes only one line ("Strength: functional. '<quoted line>'").

**Change.** In the template, write: "Ends: `a.py:120` '<quoted line>' ↔ `b.py:44` '<quoted line>'" and add "Evidence: <commits>". In step 7, add: "Could the user confirm or reject this finding in under a minute from what's written? If not, add the quote or the commit."

### 5.6 The opening section leans on exhortation (low; axioms 2 and 1)

**Problem.** "Read this first: you are the risk" and "You will be tempted" do their work only through the procedure they point to. Dumchev says lines like "you are a senior developer" have no effect. What helps is the list of failure modes, if each one maps to a check.

**Change.**
- Keep the rewritten evidence sentence from 1.3.
- Turn the temptations into a two-column list, each temptation mapped to the step that catches it:

  | Temptation | Step that catches it |
  |---|---|
  | generic smells | step 5, the knowledge sentence |
  | new layers | step 6, the "don't recommend" rule |
  | guessing the business | step 3a, the check-in |
  | folders taken for design | the step 2 module list, passed to step 3 |
  | padding | step 7, the cap |

- Move the script to `scripts/cochange.py` beside SKILL.md, following Dumchev's rule to split documentation into files (axiom 1).
