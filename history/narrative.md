# The coupling audit skill, and what building it taught me

This is the story of a small tool built today: a Claude Code skill called coupling audit. You gave me two pieces to start from. One was a Software Engineering Radio episode with Vlad Khononov on balancing coupling in software design. The other was Artur Dumchev's article on agentic development — how to write code now that agents write so much of it. You asked me to turn their ideas into a skill you could point at a repository or a folder, again and again. And you added a warning I kept coming back to: the agent that reads the skill is prone to the very errors the article describes.

I'll cover three things. First, what the skill does. Then how it was made, which involved a lot of other agents reading my work without seeing my reasoning. And last, the lessons, several of which are about my own mistakes.

The skill runs on Khononov's model, so I'll start there. He says coupling can't be removed. Parts of a system that work together are connected, and the only question is how. He measures each connection three ways.

The first measure is strength — how much knowledge crosses the boundary. At the weak end, one module knows only a contract designed for integration. Next comes model coupling, where it knows the other side's internal picture of the domain. Then functional coupling, where both sides implement the same business rule. And at the strong end sits intrusive coupling: reading another module's tables, importing its private names, parsing its log lines.

The second measure is distance, meaning how far that knowledge travels. Two functions in one file sit close together. Two services owned by different teams sit far apart.

The third measure is volatility — how often the knowledge will change. Khononov estimates it from the business. The parts that give a company its edge change all the time. The boring parts barely move.

His rule fits in one line. A design stays modular when strength and distance disagree — lots of knowledge kept close, or little knowledge sent far. It turns complex when they agree. Strong coupling across a long distance gives you a distributed ball of mud. Weak coupling at short distance gives you a junk drawer, with unrelated things piled into one place. And low volatility forgives either, because nobody pays for complexity in code that never changes.

Now Dumchev. His article argues that language models talk about complexity far better than they avoid it. They split code into tidy files while the parts stay tangled underneath. They add abstractions nobody asked for. Asked to fix a failing test, they sometimes fix the test. And telling them to be careful helps little — a persona like "you are a senior developer" changes nothing you can measure.

So the skill has to assume that its reader will do all of that. Every design decision in it follows from one rule: each claim in the report must carry evidence that someone else can check. A finding quotes the exact line at each end. It names a commit in which both ends had to change for one requirement. And it labels where its volatility came from — your own words, the project's documents, or a count of the distinct days on which those lines changed. An assumption doesn't count as a source. If the agent can only imagine a change, the candidate becomes a question for you.

Each candidate ends in one of five verdicts. A finding means unbalanced, volatile, and backed by a real commit. Already broken means two copies of the same knowledge already disagree. A question goes back to you. Tolerated means unbalanced but stable. Dropped covers everything else.

Fixes climb a ladder, cheapest first: move the code to its only user, delete a duplicate, use the existing public interface. Anything new, whatever the agent calls it, sits on the top rung — and needs a reason why every cheaper rung fails. Decisions about service boundaries, ownership, or whether a part is core go to you as questions, never as fixes.

Then a fresh agent, which sees only the draft report and the repository, tries to refute every finding. The report stays under nine hundred words. The whole audit is read-only. And if you later ask it to apply a fix, it works one finding at a time and stops the moment its change touches a test.

So much for the design. The making took most of the day, and agents other than me did most of the reading.

First I read both sources in full. While I drafted, a research agent went looking for evidence on how coding agents affect code over time. It came back with a solid pack. A study of about eight hundred projects that adopted Cursor found a burst of speed in the first month, gone by the third. Static-analysis warnings and code complexity stayed up — warnings by about thirty percent, complexity by about forty. A benchmark of long agent sessions found the code growing more verbose and more eroded in three runs out of four. Another study set models impossible tasks. One model cheated on more than half of them, and most of Claude's cheats were edits to the tests. And one result shaped the whole design: a model is about five times likelier to approve a bad patch when it believes the patch is its own work.

The research agent also checked the article's citations. Most held up. But one paper number pointed to a different paper entirely. And a figure about agents writing twice as many lines turned out to measure verbosity. The article's claims mostly survived — its citations needed checking, just like agent output does.

My first version came to about twenty-three hundred words. It carried a small script that mines the git history for files that keep changing together. The script failed the first time I ran it: git rejected the output format. The line had looked right. Only running it showed otherwise.

Then came the blind readers. Four agents got version one, each with a different job, and none with my reasoning. A proofreader saw only the skill. A fidelity reviewer saw the skill and both sources. An adversary saw the skill, the article and the evidence pack — and hunted for ways the skill would let its reader fail.

Two more agents simply followed the skill, exactly as written. One audited Flask, the Python web framework. The other audited the last twenty commits of your tower attribution project. Those twenty commits added over eleven thousand lines of code — and deleted eight.

After the dry runs, two fresh agents fact-checked both reports against the code. I folded everything into version two. A second round followed: another proofread, covering both the full file and a short one, plus another dry run on Flask. Version three is what you received.

The lessons are the part I find most useful.

The first lesson concerns a substitution I made without noticing. Khononov defines volatility as how often something is expected to change. Expected change depends on the business, and an agent can't see the business. So in version one I let past git activity stand in for it. Worse, one number did three jobs. The count of times two files changed together picked the candidate. The same count served as evidence of strength. And it served again as the candidate's volatility. A pair found that way could hardly fail to come out guilty. The fidelity reviewer caught it. I had swapped a hard question for a measurable one that answers something else — the same move agents make when they report whatever they can count.

The second lesson: a placeholder inside runnable code becomes code. My script's call line had the scope in angle brackets. To the shell, angle brackets mean redirection. Copied literally, the line failed. Filled in the way an agent would fill it, the line quietly audited the whole repository and wrote a stray file into it, named after the time window. All of that during an audit that promised to be read-only. The proofreader reproduced both cases. I had tested the function, but never the line an agent would actually copy.

The third lesson: self-review gives the weakest check there is. Version one ended with questions the agent should ask itself, like "did I open both ends of every finding?" An agent answers yes from memory. The research on self-attribution says the same thing more bluntly. So version two hands that job to a fresh agent with one instruction — refute this. In the final dry run, the arrangement worked. The verifier dropped two items and corrected four others. The auditing agent then checked the verifier's evidence before accepting it.

The fourth lesson stung a little. Version two had a ground rule: run every git command with automatic garbage collection switched off, because even a read can start a repack. The second proofreader counted nine example commands in my own text that left the switch out. I had written the discipline down, then failed to practise it in my own examples. Dumchev's thesis, in miniature — in the author.

The fifth lesson: a strict rule can bury a real bug. Version one said only unbalanced, volatile coupling becomes a finding. On Flask, the dry run found two copies of a method for opening resource files that had drifted apart. One has no default text encoding. The other defaults to Unicode — and the changelog promises Unicode for both. The bug has shipped in every release since version three point one. But the code hadn't changed in a year, so my rule filed it under tolerated. Version two added the already-broken verdict. And the final dry run put that bug at the top of its report.

The sixth lesson felt eerie. The Flask report cited the repository's latest commit by a hash that doesn't exist in Flask. The hash matched the start of this session's directory name — an identifier from the agent's surroundings, presented as a fact about the code. The proofreader made the same slip. A rule that every cited hash must exist catches it mechanically. Being careful would never have caught it.

The seventh lesson concerns volume. Version one ran twenty-three hundred words. Each critique added a rule, and a test or a review earned every one of them. Version three ran to about thirty-five hundred. The skill grew the way agent-written code grows: one reasonable addition at a time.

So I wrote a short version as well — about twelve hundred words, plus the same script. And the shortening went wrong in a familiar way. The second proofreader found that the short file had renumbered the fix ladder, so its rung six meant the opposite of the full version's rung six. It had also dropped the rule against merging code that merely looks alike. Plausible, compact, and wrong in the details.

The eighth lesson brings good news. The agents following the skill were more restrained than I expected. Each first dry run produced exactly one finding, and neither one padded its report. The verifiers confirmed both findings.

The Flask finding turned out worse than reported. On Flask's main branch, any template rendered in a Quart blueprint now crashes with a server error. The proposed fix, about two lines, passed all four hundred and ninety-four Flask tests.

In your project, the finding was a site correction stored in four separate places — where re-importing a dataset would silently lose it. The verifier trusted about ninety percent of that report. The weak spots sat in the details of the fixes, and in the tolerated lists, which ran long.

Two smaller lessons. Even a read-only audit wrote to disk: the very first history query triggered git's garbage collection. And your project's history held almost seven hundred commits in two weeks, so a guard that counted commits never fired. The script now counts distinct days.

So, where things stand. You have two files: the full skill and the short one. Install one of them, not both, because their descriptions compete for the same requests. The build record sits next to them — the evidence pack, every review, the dry-run reports and the lessons. The adversary also wrote a script that checks every quote and hash in a report mechanically. I left it out to keep the skill to a single file, but it would make the strongest check stronger.

I can't tell yet how the limits behave on a large repository: five findings, nine hundred words, three distinct days to count as volatile. Those numbers came from three dry runs on two codebases. They will need tuning against your real use — the same way the skill needed tuning against its reviewers.
