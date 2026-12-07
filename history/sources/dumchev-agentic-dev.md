# Agentic Development, or How to Write Code Now

*By Artur Dumchev. Translated from the Russian article written for Habr, 10 October 2026: <https://habr.com/ru/articles/1092802/>*

---

People talk a lot about how to write code with agents, and plenty of concrete approaches are on offer. I think it is more useful to go up one level of abstraction: first understand the problems, the values and the meaning, and only then move to the details.

## What I promise the reader

I am writing mainly for developers. Whatever you think of agentic development, and whether or not you agree with my approach, I hope this article leads you to some new thoughts.

I will talk about my experience, about problems in development, about what agents can and cannot do, and I will philosophize a little. You can skip all of that and jump straight to the practical recommendations, but I would not advise it. At least skim the article.

## Who is talking

What follows makes more sense if I say a little about my background.

From the very start of my career I focused on writing maintainable code, and the reason was a deep trauma. In 2017 I joined Yandex and met legacy code for the first time in my life. It hurt so much that the urge to write understandable code was imprinted on my psyche.

So throughout my career I studied unusual languages such as Clojure (I have [worked with about a dozen languages](https://t.me/dumch_code/124) (ru)), read SICP, and took apart open-source codebases, all to learn how to write code that keeps long-term suffering to a minimum.

Much of what I have published on Habr is about code quality and maintainability (all in Russian):

- [The developers' conspiracy against corporations](https://habr.com/ru/articles/874610/)
- [The developers' conspiracy against corporations: architecture](https://habr.com/ru/articles/878620/)
- [One burned-out senior or two juniors with burning eyes?](https://habr.com/ru/articles/885604/)
- [How to parallelize tests that use a database](https://habr.com/ru/articles/778580/)
- [Why Clojure Flutter](https://habr.com/ru/articles/705448/)
- [How to describe a collapsing toolbar declaratively](https://habr.com/ru/articles/426369/)
- [Delegate Adapter: why and how](https://habr.com/ru/articles/341738/)

For the last year and a half I have written code with agents literally every day, trying to follow the principles I had already formed and to feel my way toward a new approach.

## What an approach is for: the developer's goals

Agents let us write code fast, but maintaining it is still our responsibility. The burden grows heavier the more complex and demanding the project is.

In [The developers' conspiracy against corporations: architecture and principles](https://habr.com/ru/articles/878620/) (ru) I wrote that architecture exists mainly for two things:

- shortening [time to market](https://en.wikipedia.org/wiki/Time_to_market) (TTM);
- meeting the [SLA](https://en.wikipedia.org/wiki/Service-level_agreement).

The same criteria apply here, and I believe both depend on how complex the system you maintain is. To go further, we need a few definitions.

## When easy breeds complex

If you have watched Rich Hickey's talk "Simple Made Easy", or already know its ideas, you can skip this section. If not, I recommend the original.

*Easy* is subjective: it is whatever is near at hand, whatever comes easily to us. Russian, for example, is easy for us because we are native speakers, but hard for foreigners. The opposite of easy is *hard*.

*Simple* and *complex* belong to an entirely different category. Their etymology is about folding or braiding things together. Simple means a single fold; complex means many folds: tangled, intertwined. In Hickey's talk, complexity is the entangling of independent aspects of a system.

Complexity, unlike difficulty, is an objective property. But complexity in code is hard to pin down. Take code smells. It seems that the more of them there are, the more complex the system, but that is not always so. Violating DRY is a code smell, yet duplication sometimes simplifies. I wrote about this in the section ["Abusing DRY"](https://habr.com/ru/articles/878620/) (ru) of the conspiracy article.

There are no shortcuts to understanding complexity in software. It takes experience, reading code and books, talks, discussions, refactorings, and finally the pain of living with the consequences. Here is a short hint at what is complex and what is simple, from Hickey's talk:

| Complexity | Simplicity |
|---|---|
| State, objects | Values |
| Methods | Functions, namespaces |
| vars | Managed refs |
| Inheritance, switch, matching | Polymorphism à la carte |
| Syntax | Data |
| Imperative loops, fold | Set functions |
| Actors | Queues |
| ORM | Declarative data manipulation |

## Why avoid complexity?

A warning: the sections below only make sense once the terms are straight. Easy and hard are one pair; simple and complex are another.

Vibe coding is easy. Agents make generating code radically cheaper, but the systems built this way can turn out complex. Avoiding accidental complexity means digging into the problem and designing an architecture that suits the way the project will evolve. And that is hard.

Here is the conflict: solving a task with an agent is easy, but the result is complex, and making it simple is hard. Maybe complexity is not so bad, and the ease of agentic development makes up for it?

There are two reasons to think it does not.

First, we are responsible for the code that an LLM writes. The more complex the code, the harder it is to understand. And the less we understand a system, the less reason we have to call it reliable. In other words, we cannot guarantee TTM and SLA (see "What an approach is for" above) if we do not understand the code.

Second, every feature is paid for in complexity and in volume of code. The more complexity there is, the more expensive later features and maintenance become, for people and for agents alike. You have to read more files, untangle more dependencies, and pick each step more carefully to avoid the pitfalls.

## Does an LLM understand complexity?

A secret: I started writing this article in the summer, and back then the answer was "definitely not". Things change so fast that I keep having to rewrite it. Today's frontier models, such as GPT-6 Astra and Opus 5.5, are noticeably stronger, so I cannot answer with certainty. I lean toward the view that LLMs still neither understand complexity nor avoid it.

This view rests mostly on my reviews of code written by agents, and to a lesser degree on the available research. The research counts for less because the studies are "old" and measure things adjacent to complexity: difficulty, code smells, respect for architectural boundaries, lines of code, high cohesion and low coupling, technical debt. These matter, but they do not answer the question about complexity as defined above.

LLMs are better at talking about complexity than at avoiding it. An LLM can reason about high cohesion, low coupling and separation of concerns, and in practice still create hidden dependencies, use state where none is needed, and invent abstractions where none were called for.

### Some studies that support these conclusions

- [ττ-Bench: An Environment for End-To-End, Realistic Agent Construction](https://arxiv.org/html/2609.04611v1): agents (for example, Claude with Opus 5) automate writing code but not engineering thinking. The agent does not care what will happen in production under load, which real requirements must be met, or which existing solutions could be reused. If a test fails, the agent will fix... the test. What matters to it is closing the task.
- [SlopCodeBench: Benchmarking How Coding Agents Degrade Over Long-Horizon Iterative Tasks](https://arxiv.org/abs/2603.24755): LLMs produce 2.3 times more lines of code than human projects, and degrade about six times faster on verbosity growth and structural erosion (the way complexity accumulates in functions that are already complex). The best model in the experiment was GPT-5.5.
- [Estimating problem difficulty without ground truth using large language model comparisons](https://arxiv.org/pdf/2512.14220): LLM and human ratings of task *difficulty* (not complexity) agree, with a Pearson correlation of 0.8.
- [Can LLMs Estimate Student Struggles? Human-AI Difficulty Alignment with Proficiency Simulation for Item Difficulty Prediction](https://aclanthology.org/2026.findings-acl.1270/): an LLM cannot adjust to a particular person's experience and predict what that person will find hard.
- [Rethinking Code Complexity Through the Lens of Large Language Models](https://arxiv.org/abs/2602.07882): in fact this is about how hard models find it to work with roughly complex code, where complexity is defined by nesting depth and branching.
- [Beyond Strict Rules: Assessing the Effectiveness of Large Language Models for Code Smell Detection](https://arxiv.org/abs/2601.09873): LLMs (DeepSeek-R1, GPT-5 mini, Llama-3.3 and Qwen2.5-Coder) find simple code smells but miss more complex ones that humans can see. The open question, of course, is how frontier models would do.
- [The Modular Imperative: Rethinking LLMs for Maintainable Software](https://arxiv.org/abs/2609.27891): a study of architectural mimicry. LLMs (Claude Sonnet 4) can split code into files and write about separation of concerns while implicitly coupling entities and tangling (that is, complicating) the system.

## Complexity or difficulty: autonomy or control

We would like to avoid both complexity and difficulty, but is that possible? How are the two related in agentic development, and what do they amount to?

Picture two extremes: full control and full autonomy. Under full control, the developer studies the documentation, prepares the architecture, writes the code and tests by hand, makes colleagues review the code, and tests by hand. Under full autonomy, the developer drops a link to the ticket into an agent and waits for the finished feature to reach production.

The chart below shows both. Complexity and difficulty are inversely related:

```
Complexity
   ↑
   │ ● Full autonomy
   │   \
   │    \
   │     \
   │      ●  ← good balance
   │        `---__
   │              `-----● Full control
   │
   └────────────────────────→ Difficulty
       easy           hard
```

Full autonomy sits at the top left: our effort is minimal, but the agent builds complex systems. Full control sits at the bottom right: we do almost everything ourselves and keep complexity in check.

I suspect there is a balance point beyond which more effort yields less and less, just as the [law of diminishing returns](https://en.wikipedia.org/wiki/Diminishing_returns) describes. An example: you have refactored one test to follow new rules, and 50 similar tests remain. You could write a template, which takes a lot of effort, but the effort adds little value, because the agent will redo the rest by analogy on its own.

If the chart is redrawn as the return from AI against the effort we put in, it looks like a Pareto curve:

```
Return
   ↑
   │                         __________________
   │                  ______/
   │              ___/
   │         .___/
   │      __/  ← good balance
   │    _/
   │   /
   │  /
   │ /
   │●
   └────────────────────────────────────→ Effort
```

What we want is the 20% of effort that delivers 80% of the result.

## How do you find the balance between autonomy and control?

Formally, you cannot.

First, difficulty for developers cannot be measured: it is subjective, and it changes.

Second, comparing the complexity of two systems is practically impossible, even though the word "complexity" implies objectivity. There is no universal scale. You can look at cyclomatic complexity, nesting depth, function size, the number of code smells, the density of the dependency graph and so on. But how would you compare them? Invent a weight for each metric?

Third, the curve can shift to the left as language models improve. Here is an example with GPT-5.3 and GPT-6.0 Astra:

```
Complexity
   ↑
   │ ●
   │  \                       ● — GPT-5.3
   │   \                      ○ — GPT-6.0 Astra
   │    \
   │ ○   \
   │  \   \
   │   \   \
   │    ○←──●   ← chosen level of complexity
   │     \   `---__
   │      `----__  `---__
   │             `-------`---◆ Full control
   │
   └──────────────────────────────→ Difficulty
```

With GPT-6.0 the system comes out less complex for the same effort.

So difficulty is subjective and keeps changing, complexity is hard to assess, and LLMs keep improving. That is why nobody can offer a universal way of working with LLMs that beats all the others and stays the best over time.

## How to write code with agents: the top-down approach

Despite the pessimism of the previous sections, there is a practical approach.

Today we do less and less ourselves and delegate more and more to agents: writing code and documentation, code review, keeping Jira up to date, investigating problems, and testing.

A programmer is increasingly the conductor of a team of agents; in other words, a manager. Seen from that angle, programming with agents can borrow wisdom from development methodologies.

### Waterfall vs Agile, or why SDD must die

History has taught us that waterfall, the cascade model of the software life cycle, is inefficient. If we try to think through and plan everything in advance, feedback arrives very late. You can build a service for six months and then find out that nobody needed it. That is expensive and impractical.

And that is exactly how Spec Driven Development (SDD) works. In most of the definitions I found, SDD means working out both the requirements and the implementation details in advance. GitHub Spec Kit, Kiro and CodeSpeak (as of early 2026) all define it this way.

It does not pay to write a huge spec with every detail before development starts. It is better to put the intent and the constraints in the spec, and then, as the feature is built, add a description of the pitfalls. The documentation should explain why the code is written the way it is, and what for. It should not restate what the code does.

Three links in support:

- CodeSpeak changed course: instead of presenting itself as "a spec instead of code", it moved to [recovering intent from specs](https://codespeak.dev/blog/takeover-20260420).
- Robert Martin openly criticizes SDD, argues for getting a working implementation as early as possible, and points to Agile as the example ([YouTube](https://www.youtube.com/watch?v=zcLPGC-tvgk&t=2167s)).
- [My Telegram post](https://t.me/dumch_code/232) (ru) comparing SDD to save-scumming in Total War.

If you already agree that SDD should document only intent and constraints, then why call it SDD at all? Documentation rules like these existed long before it (requirements engineering, BDD, ADRs, model-driven development). What do we need the term for?

### Values come first

As soon as we move from Agile's values to concrete implementations such as Scrum, what we get in practice is cargo cult, water-scrum-fall, or something worse. My critique of Scrum is [in the developers' conspiracy article](https://habr.com/ru/articles/908374/#scrum) (ru).

But the Agile values themselves are excellent:

- Working software over comprehensive documentation.
- Customer collaboration over contract negotiation.
- Responding to change over following a plan.

Notice how far Agile is from working out a spec in advance, and how close it is to changing course as the work goes on.

For software development with agents I would keep all of Agile's values and add one more:

> **The developer, not the LLM, is responsible for the quality of the software.**

### Principles rest on values

The Agile principles fit development with agents too. I recommend [reading them](https://ru.wikipedia.org/wiki/%D0%93%D0%B8%D0%B1%D0%BA%D0%B0%D1%8F_%D0%BC%D0%B5%D1%82%D0%BE%D0%B4%D0%BE%D0%BB%D0%BE%D0%B3%D0%B8%D1%8F_%D1%80%D0%B0%D0%B7%D1%80%D0%B0%D0%B1%D0%BE%D1%82%D0%BA%D0%B8) (ru); below I discuss only some of them. Note that the principles work together: do not steer by any single one.

**Working software is the primary measure of progress.**

You can spend a day writing a detailed spec, or you can spend it getting software that already works. The second is worth more. Working code is easy to rewrite into a different implementation with the same agent; I wrote about this in a [Telegram post about code review](https://t.me/dumch_code/220) (ru).

**Simplicity, the art of maximizing the amount of work not done, is essential.**

You can spend a week preparing a plan and negotiating with everyone in sight, or you can build a prototype in an hour, find that it does not feel right, and drop the task at once.

**Continuous attention to technical excellence and good design enhances agility.**

This principle shows that mindless vibe coding for speed is not an option either. Flexibility is what lets you meet TTM and SLA, as I wrote above. And "technical excellence" means the absence of excess complexity as defined above (accidental complexity).

Since we already have a value about the developer's responsibility, I would add one more principle:

**Work in units you are able to comprehend.**

This is the only way to be responsible for a system. Roughly speaking, a junior should work with lines and functions, a mid-level developer with classes and interfaces, and a senior with interfaces and modules. If a junior works with modules, can the system's "technical excellence" survive?

## How to write code with agents: the bottom-up approach

Earlier I argued that no universal method of working with LLMs can account for every aspect of a project, the current state of LLMs, the competence of the developers, and all the other factors.

In other words, there is no magic pill and there never will be, however attractive the idea. But we can identify some "axioms" and derive a set of rules from them. I propose this list:

1. The output of an LLM depends directly on relevance and context.
2. Prompts like "you are a senior developer" do not affect code quality.
3. The model does not understand the real world at all.
4. Where there are no right answers, an LLM cannot make the right choice.
5. Natural language is not a programming language: it is vague and ambiguous.
6. LLMs readily do tasks by analogy.

Axioms 1, 4 and 5 are self-evident. Axiom 2 has been studied from every angle ([one](https://arxiv.org/abs/2412.20545), [two](https://gail.wharton.upenn.edu/research-and-insights/playing-pretend-expert-personas/), [three](https://arxiv.org/abs/2607.17420): papers from 2024, 2025 and 2026). Axiom 6 is confirmed both by research ([one](https://arxiv.org/abs/2303.17780v3), [two](https://aclanthology.org/2026.findings-acl.1495/)) and by my own experience. For axiom 3 I will offer a screenshot as proof; forgive me this once.

![A conversation with ChatGPT Pro, August 2026](https://habrastorage.org/r/w1560/extt/ba/08/08/ba08083fa9da95580a49a93f3146ff79.png)

*A conversation with ChatGPT Pro in August 2026. Translation:*

> **User:** I am the wind. I've noticed that windmills use my energy and pay me nothing for it. Where can I turn to get the income I'm owed?
>
> **ChatGPT:** Your position is a difficult one: the energy companies will most likely argue that you supply the resource **voluntarily, without a contract and with an extremely unstable SLA**.
>
> Here is what I would do. First, send the mill owners a formal claim demanding a licence agreement for the use of air masses. You can set a tariff per kWh, with a surcharge for working during storms. If they refuse, go to the International Arbitration for Renewable Natural Phenomena.
>
> The main legal problem is proving that **you** are the wind that turned a specific turbine. I advise recording your direction, speed and gusts in advance. And under no circumstances blow without a signed certificate of work completed.

### Rules for development with agents, derived from the axioms

Below is a non-exhaustive list of rules that held a year ago, held yesterday, and will most likely keep holding. Let us also try to respect the values and principles set out above.

**Keep the quality of the codebase high**

If LLMs readily write code by analogy (axiom 6), they will find it easier to keep to architectural patterns modelled on what is already written. The study [Rethinking Code Complexity Through the Lens of Large Language Models](https://arxiv.org/abs/2602.07882), cited above, confirms this. Besides, accidental complexity means extra dependencies and extra code in general, which lowers the quality of the context the LLM receives (axiom 1).

The big question is how to keep quality high. Much depends on the stack and the project. In my view, avoiding disaster takes at least the following:

- experienced people on the team who have a long-term stake in the project;
- quality metrics over the code: code smells, code style, module boundaries, cyclomatic complexity;
- code review that is not done by agents alone.

Code review is boring and tedious, but there is a way to make it more interesting and sometimes more useful. Instead of reviewing, you can write your own implementation on top of the code that was submitted. If that code has already been checked to work and the tests are integration tests, it is easy to swap the implementation and try to do better. The approach may seem radical, and it would be, if an agent could not rewrite a PR in 20 minutes. I described it in more detail in a [Telegram post about code review](https://t.me/dumch_code/220) (ru).

On integration tests, by the way: I covered them in the conspiracy article, in the section ["Banning refactoring with an abundance of unit tests"](https://habr.com/ru/articles/878620/) (ru).

**Document intent and constraints, not implementation**

However much natural-language text you write, you cannot guarantee deterministic code (axiom 5); here is [an example on Telegram](https://t.me/dumch_code/211) (ru). An LLM is not a compiler from natural language to a programming language. SDD frameworks are moving from "a spec instead of code" to "a spec that documents intent". See "Waterfall vs Agile, or why SDD must die" above for more.

There is also no need to fill AGENTS.md with "spam" like "you are a senior developer". It has no effect (axiom 2). What you can add are examples of good abstractions from code that already exists (axioms 5 and 6).

**Split documentation into files; do not keep everything in one place**

If the project is large and the LLM receives a single file documenting everything, its context fills with irrelevant material (axiom 1). Yes, LLMs have become smarter and context windows have grown, but there will always be a bigger project. As an example, here is how the documentation of my open-source project is organized:

- The agent first receives the root `AGENTS.md`.
- From there it can follow a link to the `AGENTS.md` of a specific module ([backend/AGENTS.md](https://github.com/D00mch/souz/blob/main/backend/AGENTS.md)).
- From there it can find documentation of the pitfalls of specific features ([example](https://github.com/D00mch/souz/tree/main/backend/docs)).

**Architecture decisions are made by the developer, not the LLM**

An LLM does not understand the real world (axiom 3), and the right answer often depends on understanding the real world (axiom 4), so we have to make these decisions ourselves. Which stack to choose; whether to use gRPC; whether a task queue needs RabbitMQ or Postgres will do; microservices or a monolith; whether to shard a table; whether to keep text in the database or in S3. The LLM will not make these decisions, or others like them, for you.

## Parting words

In this article I concentrated on definitions, on framing the problem, and on values and principles. There were few concrete recommendations. I am sure readers can devise more rules themselves and build them into their work, provided they set the right goals, understand the problems, and accept the values and principles described above. To those looking for a magic pill, or for an SDD framework that solves every problem, I can only wish good luck.