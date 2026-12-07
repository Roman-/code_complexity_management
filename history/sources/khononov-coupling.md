# SE Radio 662: Vlad Khononov on Balancing Coupling in Software Design

**Host:** Jeff Doolittle · **Guest:** Vlad Khononov, software architect, author of *Learning Domain-Driven Design* (2021) and *Balancing Coupling in Software Design* (2024)

*Edited from a machine transcript of the [56-minute episode](https://se-radio.net/2025/04/se-radio-662-vlad-khononov-on-balancing-coupling-in-software-design/). Filler, false starts and the show's intro and outro announcements are cut, misheard terms are corrected, and speaker turns are assigned from context.*

## Key ideas

- **Complexity.** The definition comes from Dave Snowden's Cynefin framework. A system is complex when the only way to learn what a change will do is to make it and watch. In a *clear* system you already know; in a *complicated* one an expert can tell you. Essential complexity belongs to the business domain and can't be removed; accidental complexity is what the design adds.
- **Modularity** is the opposite of complexity: you know where a change goes and what it will affect. Each design decision moves a system toward one or the other.
- **A module**, by the 1970s definition, has well-defined functionality, a public interface, and the potential to be compiled independently. Services, namespaces, classes and methods all pass the test, so modules are fractal: they appear at every level of abstraction.
- **Coupling** can't be eliminated, because no system works without connections between its parts. Vlad measures it on three dimensions:
  1. **Integration strength** is how much knowledge crosses a boundary. It has four levels, from weakest to strongest: *contract*, *model*, *functional* and *intrusive* coupling. They adapt the six levels of structured design's module coupling (1970s). Connascence (Meilir Page-Jones, 1990s) grades the degree inside each level.
  2. **Distance** is how far that knowledge travels, from the same file to separate systems. The farther it goes, the more a cascading change costs.
  3. **Volatility** is how often the components are expected to change.
- **Strength against distance:**

  | | Low distance | High distance |
  |---|---|---|
  | **High strength** | High cohesion (modular) | Big ball of mud (complex) |
  | **Low strength** | Unrelated things piled in one boundary (complex) | Loose coupling (modular) |

- **The formula.** Modularity = strength XOR distance. With time added: (strength XOR distance) OR NOT volatility. Complexity is tolerable where nothing will change, so reading a frozen legacy system's database directly can be fine.
- **Estimating volatility** with domain-driven design's subdomains. *Core* subdomains carry the competitive advantage and change most. *Supporting* ones are needed but boring, such as a CRUD screen, and change little. *Generic* ones are solved problems you buy or adopt.

---

## Introduction

**Jeff:** Welcome to Software Engineering Radio. I'm your host, Jeff Doolittle. This episode explores how to balance coupling in software design. Coupling and the related topic of complexity have come up in previous episodes. In episode 638, Nick Tune and Jean-Georges Perrin talked about architecture modernization. In episode 637, the topic came up when Steve Smith shared his views on software quality. And in episode 520, John Ousterhout discussed his book *A Philosophy of Software Design*, which also explores coupling and complexity.

Today we'll be talking with Vlad Khononov about his book *Balancing Coupling in Software Design*. Vlad is a software architect with extensive industry experience, working for companies large and small in roles ranging from webmaster to chief architect. He currently helps companies make sense of their business domains, untangle monoliths, and tackle complex architectural challenges. In 2021 he wrote *Learning Domain-Driven Design*, followed by *Balancing Coupling in Software Design* in 2024. He also speaks publicly on domain-driven design, distributed systems, and software architecture. Vlad, welcome to the show.

**Vlad:** Hey, Jeff. Thank you so much for having me.

## Why a whole book on coupling

**Jeff:** Really glad you're here. So let's kick it off. A lot of ink has been spilled on the subject of coupling. What compelled you to write a book on it?

**Vlad:** Well, in my opinion, not enough ink has been spilled on this topic, and I had to spill much more. Now, seriously: if you look at most software engineering and software architecture books, you'll find a section dedicated to coupling, maybe a chapter — at most a chapter. I decided this topic is way too important, so I'd do the opposite: dedicate a whole book to coupling, with one chapter about everything else.

## Complexity, defined through Cynefin

**Jeff:** Great. You mention in the book, and we've spoken about this before, the idea of complexity in the context of coupling. It comes up a lot in those previous episodes and in some of the books I mentioned. Do you have a different perspective on how complexity and coupling relate to each other, or on the definitions of those terms?

**Vlad:** Yeah, of course. When a software engineer tries to deal with coupling, the goal is usually to address complexity. We want to manage the complexity of our business domain and the complexity of the software solution we're designing: to control how that complexity affects the design, and to minimize the accidental complexity the design introduces. That's the overall goal of my framework. It's a way to manage complexity through the management of coupling.

To manage complexity, we need to understand what it is and agree on how we define it. There are many definitions, some of them complicated. The one I prefer for software design comes from the Cynefin framework by Dave Snowden. Cynefin is a decision-making framework: it helps you make decisions in different situations. Basically, what Dave says is that complexity is a function of an action and its result. If you're working on a system, you want to introduce a change, and you know exactly what's going to happen, that's not a complex system. You're dealing with something clear, or obvious. If, on the other hand, you don't know what's going to happen, but there's some external expert you can consult who will tell you, "If you do this, that will happen," again, that's not complexity. In the language of Cynefin, that's a complicated domain, or a complicated system.

Now, if the only way to truly find out the outcome of an action is to make the change and then observe the results — in other words, the outcome can only be deduced in retrospect — then you're dealing with complexity. In software engineering, say you're working on a project designed as a big ball of mud, or rather not designed at all, and you want to make a change. The only way to find out what's going to happen is to make the change and observe the results — hopefully in a development or testing environment, not in production. That's complexity. Or maybe you think you know what's going to happen, but you deploy to production and a month later discover that something else happened. Again, that's complexity, and that's what we want to avoid. The goal of my framework is to take us from that retrospective knowledge all the way back to the clear domain, where we have at least some understanding of what will happen if we do something.

## Essential and accidental complexity

**Jeff:** So it sounds like you're saying that just because something exists in a complex domain doesn't mean we can't find ways to move it into those other domains over time, using various techniques.

**Vlad:** Yeah, exactly. And here it's worth differentiating between two types of complexity. One is the essential complexity of the business domain. Say you're working on a medical system or a financial system. That's not an easy system to build, right? The business domain is complex, and there's nothing you can do about it. However, the design you're architecting is something you can control. There you can either introduce accidental complexity, or you can manage the complexity of the business domain and, instead of accidental complexity, design a modular solution: one that's much more predictable and much easier to change in the future.

## Modularity as the opposite of complexity

**Jeff:** And you just brought in a new word, which I think is great. We've talked about complexity and coupling, and now you've brought in modularity — another word on which much ink has been spilled and much podcast time spent. Talk a little about the relationship between those three concepts. I think that'll set us up for the rest of this conversation.

**Vlad:** Yeah, sure. So again, not enough ink.

**Jeff:** Not enough. Fair.

**Vlad:** So first, we've agreed that we want to avoid complexity. The second agreement is about what we want to achieve, and that's modularity. We can treat modularity as the opposite of complexity. Complexity makes a system hard to change, hard to evolve, hard to extend; the goal of modularity is the opposite. Say you're building a system, and it works: it implements its current functionality, its business requirements. Awesome. But if people are using it, then tomorrow, a week from now, a month from now — it doesn't matter how long it takes — they will ask for more features, and we'll have to extend it. So I'd say the goal of modularity is to extend the goals the system addresses. It should address not only the goals needed today, but also make it easier to implement the goals that might be required in the future.

I don't mean implementing every functionality that might be requested in the future; that's not possible. But reasonable changes the users might request should be clear and easy to implement, without that sense of wading through a big ball of mud. It should be clear what you have to change to implement those future business requirements. So we have two opposites, complexity and modularity, and each software design decision you make takes the system toward one or the other. Where should it go? Probably toward modularity. And how we get there probably has something to do with coupling.

## What a modular system looks like

**Jeff:** Okay, we'll explore that more in a second. For listeners to whom these concepts are new, can you give an example of what they'd expect to see? Most people can picture a big ball of mud: long methods everywhere, or class explosion with no sense of how things fit together, or maybe 50 Docker containers with all kinds of complex... who knows. You could have a distributed ball of mud. That's easy to conceive. It might be harder to conceive what a good modular system looks like. And adding to that: what is a module? Modularity is a good thing, but what's a module? This is another place where not enough ink has been spilled. We can go back 50 years to David Parnas's paper "On the Criteria To Be Used in Decomposing Systems into Modules," but he doesn't necessarily give a definition that still holds up today. So I'm curious what your thoughts are.

**Vlad:** I'll address the first part of your question first: what is the modular design we want to achieve? I'd say it boils down to two things. First, say you have a new business requirement to implement, or a change to an existing one. You want to know exactly which place in the system has to change. Second, when you make the change, you need a certain level of confidence about what will happen. Again, you don't want those surprises in production a month later. So for me, the goal of modularity boils down to where to change, and what effect my change will have on the rest of the system. I don't want to be surprised.

**Jeff:** Okay. So my experience would be: I know where to go to make a given change. The counterexample is that it could be anywhere, and who knows — the complex system, where I only see the effects after I've acted. But can you give some specific examples? I walk into a codebase and it's modular. What am I going to see? How does it guide me to where I should make a change? I'm sure it differs by language and framework, and maybe there are different levels of modularity, but give listeners some flavor of what they'd expect in a well-designed system.

## What a module is

**Vlad:** That takes us to the second part of your previous question: what is a module? There are so many misunderstandings and interpretations. One that's really popular nowadays is that a module is a logical boundary within a service or physical component — in .NET it's a namespace, in Java a package. And then there's the definition of a component as a physical boundary: services, systems, all those deployable units.

However, I'll ask you, until the end of this podcast, to forget these definitions. Instead, I'll do what you suggested: rewind 50 years and talk about how modules were defined when the terms *module* and *modularity* were first introduced to software engineering. Back then, a module was defined by three criteria. First, a module implements some well-defined functionality: if you look at a boundary, you can describe what it does. Second, it exposes a public interface through which the rest of the system — its other modules — can execute that functionality. And third, the one I'd say is most important nowadays: a module should have the *potential* to be compiled independently. It doesn't mean we should compile it independently; the potential should be there.

So, take a service or a microservice. Does it fit that definition? If you can explain the functionality it implements, it has a public interface, and it's already independently compiled — awesome, it's a module. Now look into its internal structure. Say it's implemented in C#, because I love C#. In C# you'll find a bunch of namespaces. Each namespace has a name and some functionality implemented within it. Can you describe it? Say the answer is yes. Does it have a public interface? It does. Can it be independently compiled? Yes. So a namespace is a module as well. Within that namespace we'll find a bunch of classes. Each has functionality we can describe and a public interface, and it can be independently compiled. Should it be? Depends, but the potential is there. So a class can be a module too.

We can zoom in even deeper, to a method within a class. Does it have well-defined functionality? If it does, awesome. A public interface? Its signature, through which it's called. Can it be independently compiled? In many languages, it can. Probably it shouldn't be, but you can do it. So even a method can be a module.

What we're getting to is that modules are fractal. There are different levels of abstraction — or layers of abstraction, doesn't matter. As Dijkstra famously said, the purpose of abstraction is to create a new semantic level in which one can be absolutely precise. So we have different levels of abstraction, with different types of modules at each level. And going back to complexity: each level manages complexity. The level of detail about the business domain or the implementation that it uses — in the definitions of its public interfaces, for example — will differ, but at every level the goal is to manage complexity. So, to your question about what you should expect to see: modules are found at different levels of abstraction, and all of them should manage complexity, in a fractal-like hierarchy.

**Jeff:** Summarize again the three elements that make up a module, just to make sure it hits home with listeners.

**Vlad:** First, well-defined functionality. Either you can describe what a module is doing, or you have to resort to reading its implementation details. If you have to read the implementation, you don't know what it does — you're describing *how* it does it, not *what* it does. That's the first point.

**Jeff:** That's a good clarification, because it means that in a way it's a black box: I can describe what it's going to do without needing to know the details of how.

**Vlad:** Yeah, exactly. That's number one. Going back to that wonderful book you mentioned in the introduction, *A Philosophy of Software Design*: I love how the author defines what makes a good module. It's one that compresses all the knowledge about its implementation details into a short, easy way of saying what the module does, what functionality it implements. As opposed to having to read the implementation, or saying this module does this, and that, and that, and a bunch of unrelated things. That's also problematic; it goes against the definition of a module.

## Deep modules and public interfaces

**Jeff:** It's helpful that you bring up John Ousterhout. To give listeners a visual picture: he talks about deep versus shallow modules. Picture a very wide, shallow rectangle with a lot of connectors on top. That's a shallow module: it doesn't provide much functionality, and it exposes a lot of its internals through a very broad API, with lots of methods or interfaces or whatever it might be. A deep module is more like a vertical rectangle: a narrow surface with few connectors, and rich, deep functionality below it. That leads into the second piece of your definition, the public interface. Having one matters, but I think what that interface looks like matters too, because it may be more or less helpful depending on how well it aligns with what Ousterhout describes.

**Vlad:** Yeah, so here I have to resort to the default answer: it depends.

**Jeff:** Software architects.

**Vlad:** Yeah. It depends on the level of abstraction you're working on. If you're working with services or microservices, the interface will be a web API, a REST API, or the events or messages the service consumes or publishes, synchronously or asynchronously — all the ways it interacts with its environment. At the other end of the spectrum, for a method, the signature is its interface: that's how external methods or modules execute its functionality. It can be private, locked inside its object, or public; it depends. But it has to provide a convenient, easy-to-understand, well-defined way to execute its functionality. Whoever needs that functionality shouldn't have to read through its implementation details to figure out how to use it. That's the goal.

**Jeff:** Okay. So we've revisited the first two parts of the definition. What was the third again?

**Vlad:** The third property is that potential of being independently compiled. Why is it important? If the potential isn't there, the component you're looking at — that potential module — isn't really a module. It can't be compiled, deployed or tested independently of some other things, so they should probably be treated as one boundary, one module.

**Jeff:** And would that be partly because, if it can't be independently compiled, there's some form of coupling we need to address that we've missed?

**Vlad:** Yeah. Something forces you to always work on those two — I don't want to say modules — let's say two components together, at all times.

## Is modularity the only answer to complexity?

**Jeff:** Okay, great. So in my mind I have a spectrum. On one end is complexity, which by your definition means I can't know the effects until I've acted and observed the outcome, as opposed to things where someone knows what will happen, or I know because it's clear and obvious. On the other end is modularity. I wonder whether other people have different perspectives. Is modularity the only way to deal with complexity?

**Vlad:** My thoughts are based on my experience, experience tested on the battlefield, and it says yes: that's the only way that works. When I present on this topic, people sometimes disagree when I say a design decision takes you either toward complexity or toward modularity. They say a system can be both — modular in some places and complex in others. And that's correct. But if you're making a design decision — introducing a new module, a new boundary, a new method, a new interface — I still claim that decision takes you either toward complexity or toward modularity. Yes, the overall system can be both at the same time, because its parts are designed in different ways. But at the level of individual design decisions, it's one or the other.

**Jeff:** That makes sense, because to extend your thought: I could have an implementation that's complex, but if the public interface is simple and hides that complexity from whoever integrates with it, that's the dance between a system having both complex parts and modular parts. Is that what you're implying?

**Vlad:** Yeah, absolutely. As Eric Evans said, not all of a large system will ever be well designed. There will be parts that aren't business-critical or mission-critical, where it's okay to cut corners. How to identify those areas — I hope we'll get to that in this podcast.

## Cutting corners

**Jeff:** We'll definitely want to get there. Can you give a real-world example of the problem if I tried to perfectly design every single aspect of something? What would be the impact, compared with cutting some corners here and there?

**Vlad:** Well, if you're a startup, you're not going to deploy anything. As a startup, what you want is to address the essential complexity in the business domain. You want to provide a solution for people you hope will be your customers. You hope you understand the problem they need help with, and you hope your solution will address it. Will it? The only way to know is — sorry, that's complexity. If it were easy, everyone would be doing it. So you have to do it and observe the outcome. That's complexity in the business domain, and to get that feedback, you need to cut corners. If you don't, your competitors will, and they'll get to market much faster than you. So we have to balance our desire to build beautiful, well-designed, modular systems against the real world, where sometimes it pays to cut corners.

**Jeff:** I think even of a construction project, sitting here in my home, and you in yours. There are tolerances for how precise, say, the stick framing in my wall is. If somebody had been precise down to the millimeter, it would have increased the cost, slowed things down, been way overdone. Instead, we cover it with sheetrock and move on. It's good enough: it does the job and solves the problem of structure. It doesn't need to be designed to that level of detail.

**Vlad:** Right. Well, don't get me started on my home, because so many corners were cut here.

**Jeff:** Oh, yes — you *can* cut too many corners, which we want to avoid. But let's not go there. Listeners can go back to the episode with Steve Smith on software quality that I mentioned at the top of the show.

## Coupling as shared knowledge

**Jeff:** In the meantime, let's get back to coupling, which of course is the highlight of your book. In the book you take some previous models for identifying coupling — it would be great if you could name them, for listeners who want to trace this conversation back to Yourdon and Parnas and the other people from way back in the day — and you come up with a new approach. What issues did you see in the previous models, and how is yours different?

**Vlad:** First, why coupling? Once we have those opposing properties — a design that can be either complex or modular — there's something in the middle shared by both of them: something that lets us control the outcome, if we learn to control it. In my opinion, that's coupling.

So what is coupling? In simple words, if two things are coupled, they're connected. If one method calls another, they're coupled; there's a connection. Two objects, same thing. Two services integrated one way or another are coupled. So first of all, coupling isn't something we can eliminate. Take the slogan "let's decouple everything." You can try, but you won't build any system without those integrations, those connections. We need coupling. What we should do is look at it and understand how those connections can be designed: what design decisions we can make about them, and how they'll affect the overall system — and our stress levels in the future, when we have to change them.

The first thing to look at is knowledge. Say we have two modules integrated with each other, on any level of abstraction: two methods, two services, two systems, whatever. To work together, they have to know something about each other. At minimum, the caller has to know what functionality is implemented by the module it wants to execute. Or maybe, by using its public interface, I get some knowledge about its internal structure — for example, the model of the business domain it uses internally. Or maybe there's no public interface at all, or there is one, but I've decided I have a smarter way of integrating, like going straight to its implementation DLLs.

Say both of us are implementing microservices, and as we all know, microservices should be integrated through public interfaces, through APIs. And I say: okay, Jeff, your public interface is amazing; however, give me your database. I'll take whatever I need and make some changes there, and that's it.

**Jeff:** If only no one ever did that. But it happens all the time.

**Vlad:** Yeah. So the knowledge exchanged between integrated modules can be knowledge of public interfaces and integration contracts, or it can spill details of a module's internal structure, or knowledge of the functionality a service implements. By the way, say we have two components in a system that aren't integrated at all, not aware of each other. But they implement the same business rule or the same business algorithm. So that knowledge of the business domain is duplicated in both modules — they're integrated wirelessly, let's say. There's no explicit interface through which that knowledge flows. When that knowledge changes, guess what: one of them will be changed for sure. For the second one, the question is when.

So that's the first aspect of coupling: how much knowledge is exchanged across coupled, integrated components. The more knowledge we exchange, the more cascading changes will follow. Minimize the knowledge and you minimize cascading changes; maximize it and you maximize them. Back to the two microservices: tomorrow you change the schema of a table your microservice manages, which I'm using in — let's call it an impolite way. I've introduced a dependency on your implementation details. It's as if I'm saying: whatever you change in your implementation has huge potential to cause cascading changes in my service. Best case, you tell me you made a change. But you shouldn't have to, so instead you just deploy your changes, and suddenly my service stops working in production. I have a sleepless night, then find out the table schema changed, and introduce a corresponding change in my service. So that's the knowledge part.

## From module coupling and connascence to integration strength

**Vlad:** Now, back to your question about the history of coupling in software engineering. There's a methodology called structured design. Work on it started in the late '60s, and the first books were published in the early '70s; it was like the domain-driven design of those days. It introduced a way to evaluate coupling, a model called *module coupling*. It had six levels, defined in terms of the programming languages popular back then, like COBOL and Fortran and other fun stuff we're not really familiar with nowadays — and, let's be honest, don't want to be. The levels were data coupling, stamp coupling, control coupling, external coupling, common coupling, and all the way to content coupling. Those levels describe what I just said: the different types of knowledge that can be exchanged across module boundaries.

The problem with that approach — nowadays, not back then; it was awesome back then — is that it's really hard to use today. First, people aren't familiar with Fortran. People are so lucky nowadays, right? To understand the difference between common coupling and external coupling, you have to understand what those keywords meant in those languages. It also had six levels, and some of them described the same things but had to be separate because of how those languages were defined. Nowadays we don't need that. That's why in my book I introduce a different model, called *integration strength*. It has only four levels, which adapt the six levels of structured design and make them much easier to understand, remember and use.

So instead of data coupling, I say *contract coupling*. If all your modules know about each other is integration contracts, awesome: that's contract coupling.

**Jeff:** These would be the public interfaces and the public data contracts those interfaces expose, correct?

**Vlad:** Yeah, exactly. Stamp coupling is basically about models. Say you have a model of the business domain used in your service, and you expose it. Whenever you have to change or evolve that model, as long as it's exposed across the boundary, the change will affect whoever uses that public interface. So instead of stamp coupling, let's call it *model coupling*: knowledge of a model exposed across the boundary. Next come control, external and common coupling, which in our world can be called *functional coupling*, because what they describe is knowledge of functional requirements — the functionality the modules implement. And then there's content coupling, which in structured design is about introducing dependencies on implementation details: instead of working with public interfaces, you integrate through private interfaces or other implementation details. Let's call it *intrusive coupling*; that's easier to understand and use. So overall we have four types of knowledge, four levels: contract coupling, model coupling, functional coupling and intrusive coupling.

That was the model introduced in the '70s. In the '90s, a different model for evaluating coupling was introduced by Meilir Page-Jones, called *connascence*. It's much more detailed: it provides more granular types of knowledge that can be exchanged across the boundaries of objects, and it's oriented toward the object-oriented paradigm. So which is better, structured design's module coupling or connascence? There's no point drawing parallels between them — what this level in structured design means in connascence, which one is better, which one I should learn. It makes no sense, because they describe different things.

Structured design's module coupling — and so integration strength — describes types of interfaces: what type of knowledge is exchanged. That's important because, as we'll discuss, we need to evaluate the amount of knowledge exposed across boundaries, and we don't know how to weigh it. What are the units, kilograms or pounds? So instead we differentiate between types of knowledge. If we have model coupling, we know it shares more knowledge than contract coupling and less than functional or intrusive coupling. Connascence is still very useful for looking deeper into the complexity of the knowledge within each type of interface. So in integration strength, I use the adapted structured-design terms to differentiate four types of knowledge, and within each one you can evaluate the degree using a subset of connascence. We had module coupling in the '70s, connascence in the '90s, and now integration strength combines them, adapts them to our world, and makes them easier to use.

## The second dimension: distance

**Jeff:** So you've summarized how those previous models of coupling have been brought together and simplified in your model, as it relates to knowledge sharing — integration strength. Is there another aspect of coupling that helps people conceive of how to design their systems?

**Vlad:** Yeah, absolutely. Knowledge sharing, or integration strength, is only one of the three dimensions through which coupling affects your design. The second is space. You're sharing knowledge — is that good or bad? We don't know, because it depends on other factors. One of them is the physical distance that knowledge travels.

Say two modules share knowledge of their functional requirements, so there's functional coupling between them. Good or bad? It depends on the distance. If those modules are microservices, we're sharing a lot of knowledge across them, which means a lot of cascading changes. Probably not something I want in my design. On the other hand, say the two modules are close to each other: two classes in the same namespace, and there's no other way to implement them, because that's how the business requirements define the system. Yes, they share knowledge, and yes, there will be cascading changes. But they're close to each other. When those changes happen, the cognitive load won't be nearly as high as modifying two microservices simultaneously. They're in the same folder, maybe even the same file, so I know I have to change both, and how to make the change and what its effects will be is pretty obvious. So we have the dimension of space: the distance that knowledge has to travel to reach its destination.

## Strength and distance together

**Vlad:** Once we have those two dimensions, we can talk about interesting combinations of values. Say we minimize the knowledge shared across boundaries: we share only integration contracts, without spilling any details of how our modules are implemented internally. If we then maximize the distance, we get modules with quite a large distance between them, and that's okay, because they won't have to change together. We minimize cascading changes by minimizing knowledge. Great.

Now, what if, as I mentioned a minute ago, we can't minimize the knowledge? Sometimes we have to share knowledge of functional requirements, or use the same model of the business domain, or maybe even implementation details. So say we share lots of knowledge. To manage the cognitive load we'll experience in the future, we bring the modules close to each other. High knowledge, low distance: that relationship describes *high cohesion*. These things will change together; they have to, because of the business requirements, and there's no way around it. So we make our future lives better by putting them close to each other, so that when we have to change them together, the change is easier to implement.

So again: low knowledge and high distance is what we usually call *loose coupling*. The opposite, high knowledge and low distance, is *high cohesion*.

Now, what if both dimensions have high values: a lot of knowledge shared across a large distance? Guess what happens in your future. Those two modules will change together whenever the business requirements change, and each of those changes will have to propagate across the whole system to the other components integrated with them. You have to chase those distant modules all over the place to modify them together, forget some of them, discover them in production — all the fun of living with a big ball of mud. That's complexity. The cognitive load of evolving that system in the future will be insane.

A bit more counterintuitive is the opposite relationship. Say I have a number of modules that don't share much: maybe the lowest level, contract coupling, or maybe they're not integrated with each other at all, so the shared knowledge is basically zero. And I put them close to each other. So both the integration strength and the distance are minimized. When I give conference talks on this topic, I ask the audience to vote: who thinks this is a good design, and who thinks it's bad? Usually it's a draw, 50-50.

**Jeff:** Well, right now I have a utils or helpers project in mind, a grab bag of everything. Is that what you're describing?

**Vlad:** You know what, let's get back to utils and helpers in a few minutes. For now, let's talk about business-critical stuff: business objects not related to each other, put close to each other. Is that good or bad? On the one hand it sounds okay-ish: they won't change together, and we're minimizing the knowledge. But it's a tricky question, because if we only had two modules — let's be honest, who cares? In a real project, those things aren't limited to one or two; they grow toward infinity. Say you have a dozen, or a hundred, unrelated modules located close to each other. They won't change together, but your future self will have to change one of them. And when we talked about the goal of modularity, we said it should be easy to understand where the thing you want to change is located. Suddenly we're back to cognitive load: you're looking at a bunch of things shoehorned into the same boundary, and you have to find the one to modify. Cognitive load again, so complexity again. When both values are low, the design introduces complexity as well.

So overall, looking at integration strength and distance: if they have opposing values — one high, the other low — the design takes you toward modularity. If their values are equal — both high or both low — it takes you toward complexity.

## The third dimension: volatility

**Vlad:** And now let's talk about the third dimension, time. The first was strength, the gravitational pull that components have toward each other. The second was space, the distance that knowledge has to travel. The third is time. Why does it matter? Say I have two modules with intrusive coupling between them, and they're two separate systems. So there's a large distance between them, and a lot of knowledge shared, because of the intrusive coupling. That's another tricky question I love to ask at conferences: is this design necessarily good or bad? It depends.

**Jeff:** Sure, of course.

**Vlad:** So let's talk about what it depends on. If that's how I'm designing the interactions between business objects in a part of the system that implements business-critical functionality, that's bad. On the other hand, say we have a legacy system, and you know how legacy systems work. They work. How? Nobody knows. They just work. And they won't change, because nobody has the courage to touch them. But sometimes you need to interact with them, to take some data from them. If that system is legacy and isn't going to change, then I don't care. I can introduce intrusive coupling: go straight to its database and take whatever I need, because nobody will change that schema.

That takes us to the dimension of time, or *volatility*: how frequently our components are expected to change. For something like a legacy system, or that utils namespace, or helper objects that are just a bunch of string operations that hopefully won't change very often, it's okay to tolerate some complexity by putting them together. It's okay to introduce intrusive coupling to a legacy system, because of low volatility.

## Estimating volatility with DDD subdomains

**Vlad:** Now, how do we evaluate volatility — analyze the system and decide that it's okay here because we don't expect many changes? There are different models for predicting the future. The one I prefer, as a domain-driven design fanboy, is DDD's subdomains. Basically, DDD says that in any business domain you can identify three types of subdomains.

You'll find *core* subdomains, which describe core, business-critical functionality. If you make a mistake there, trouble follows. The opposite of a core subdomain is a *supporting* subdomain: something you have to implement, but that isn't business-critical — say, some CRUD data-entry screen. It's boring. Implementing it isn't interesting, it's obvious how to do it, there's no complexity in that part of the business domain, and the business isn't interested in evolving it, because it won't affect the company's bottom line. Comparing the two, core changes much more frequently, because it's all about the company's competitive advantage, and the business wants to optimize it over time.

The third type is *generic* subdomains. The previous two we have to implement ourselves; generic subdomains are something somebody has already implemented for us. These are complex problems that aren't worth solving yourself. You use some product that implements the functionality; your competitors use it too, nobody cares, and it doesn't affect your bottom line. Will that generic solution change? It might — there will be security fixes, new versions — so there's some volatility, but it's a solved problem, and we're not interested in solving it. We focus on core and supporting subdomains: one is an interesting problem, the other a boring problem, and the interesting problem changes much more frequently than the boring one. That's the model I prefer for evaluating volatility. In the book I go much deeper into other things that affect volatility, because poor design can make even a supporting subdomain quite volatile, when business-wise it shouldn't change that often.

**Jeff:** Can you give an example of a supporting subdomain?

**Vlad:** Say you're building a marketing company that offers an innovative way of optimizing advertising campaigns, to make them as profitable as possible: showing ads in the most effective way, on the cheapest ad spaces, and so on. Its core subdomains are all about those optimizations. However, you still have to manage your advertising materials, like the banners you'll show or the landing pages. So you need some CRUD data-entry screen for that creative catalog. Is that interesting? No. If I design it better, will it make the company more profitable, or make it easier to optimize campaigns? No. So the creative catalog is a supporting subdomain, whereas the optimizations — the service the company promises its customers — are its core subdomains.

## Putting it together

**Jeff:** So we've explored three dimensions of coupling. Integration strength, measured by how much knowledge two modules share. Distance, which we can think of as the space between modules. And volatility, how subject something is to change over time. That's a lot to hold together in an audio format — and of course, get the book and read it — but can you bring it all together for listeners as we come to the end of this episode?

**Vlad:** Yeah. First, if we take integration strength and distance and put an XOR — exclusive OR — between them, we can express complexity and modularity. Modularity is strength XOR distance: if the values differ, great, you have modularity; if they're equal, you have complexity. As we said in the first part of this podcast, sometimes it's okay to cut corners and introduce complexity. So we can extend the formula: put the relationship between strength and distance in parentheses and add OR NOT volatility.

> (strength XOR distance) OR NOT volatility

That means if volatility is low, it's okay to have complexity: strength and distance can be both high or both low. But if volatility is high, make sure one of them is high and the other low. That way you're helping your future self find the place that has to change, and predict what the outcome of that change will be.

## Closing thoughts

**Jeff:** I appreciate that cognitive load has come up a couple of times, along with the idea of not hating your future self. Is there anything else you'd hope listeners take away from this episode?

**Vlad:** I'd say coupling is way too important. It's there in any design decision we make, whatever the level of abstraction, whatever type of component, whatever language we're using. Even in something some people might not consider a programming language, like HTML, strength and distance are there. So whether you read my book or a different one, make sure you understand how coupling affects your systems, and how it affects the cognitive load your future self is going to experience.

**Jeff:** If listeners want to learn more, where can they go?

**Vlad:** I spent over five years writing *Balancing Coupling in Software Design*, and I put my soul into it. Everything I know, I tried to condense into those 300 pages. Listeners can follow me on Twitter or on Bluesky; my handle is vladikk. My blog is vladikk.com, which is not really alive lately, but...

**Jeff:** You can go update it before we publish the episode.

**Vlad:** Let's be honest, I'm not going to do it.

**Jeff:** Okay, okay. That's fine. Well, Vlad, thank you so much for joining me on the show.

**Vlad:** Thank you so much, Jeff, for having me. It's a pleasure and an honor to be here.

**Jeff:** This is Jeff Doolittle for Software Engineering Radio. Thanks for listening.
