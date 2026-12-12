# Intelligence from first principles

**Browse the Library online: [imaddabbura.github.io/intelligence-from-first-principles](https://imaddabbura.github.io/intelligence-from-first-principles/)**

I want to understand learning, modeling, intelligence and statistical structure from first principles deeply enough to discover better ways of building intelligent systems, and to explain those insights clearly to serious people.

I am especially drawn to the **mathematical anatomy of learning systems**: how their representations, objectives, assumptions and learning dynamics fit together. I want to understand which structures make learning possible, why they work, where they fail and what those limits suggest about how to build better systems.

This collection is part of that work. I use podcasts, lectures, courses and papers to find ideas I can reconstruct mathematically, test and explain in my own words.

## One Library

The [core](core/README.md) lists the ideas to master before branching out: 32 lenses and 35 phenomena, each with its root text, a teaching source where needed, and for phenomena a current-status source. 26 of them form the first tier.

Everything else sits in one [Library](https://imaddabbura.github.io/intelligence-from-first-principles/): 520 items from 24 sources in a single list, all in the same form. Each entry says why the item is here and what a closer look should settle, and is tied to the core ideas it serves. Pick a core idea to see its root text, where to start, and every item that teaches it or goes deeper, best sources first. Search and the source filter work across the whole list. Under the results, a collapsed group lists what was read in full and left out, each with the reason, so a search or a core idea also shows what else exists on it.

To use it offline, clone or download this repository and open **`index.html`** in a browser; it needs no installation, and video thumbnails load from YouTube only when you are online.

## How I choose material

I examine the publisher’s summary, notes, chapter headings and references to decide whether an item deserves a place. A place in the Library is a reading decision. It is not a recommendation to watch, and it does not validate the speaker’s claims. The [methodology](#methodology) explains the criteria.

## How this was made

I set the research objective and selection criteria and used AI agents to screen sources, map the fields’ foundations and tie items to core ideas. This is not a claim that I have watched every item or checked every claim. Entries are judged from publisher descriptions unless they say otherwise.

Downloaded transcripts, audio and complete publisher descriptions stay in my private research archive. [Attribution and source coverage](ATTRIBUTION.md) explains what is included. Earlier versions of this repository carried AI-assisted transcript reviews of 131 Machine Learning Street Talk episodes and a study path built on them. I removed them on 22 November 2026 in favour of one Library in one form; the git history keeps them. On 11 December 2026 I used those readings to narrow the podcast's share of the Library to the 47 episodes rated core, leaving out repeats of a topic that another episode or the guest's own lecture or paper covers more deeply; [the Machine Learning Street Talk page](collections/mlst/README.md) lists each episode left out and why. On 12 December 2026 I added a [question-first search](collections/question-first/README.md): starting from the seven guiding questions and not from people already here, AI agents found 198 people the Library did not have and read 106 of their papers in full. I kept the 16 papers that two independent readings both rated core, with 14 lectures by their authors on the same ideas; the lectures have not been watched.

## Sources

Machine Learning Street Talk was the first source. The others are lecture series, institutes, conferences and the originators’ own writing, each with its own scope and snapshot date, listed in [Sources and coverage](SOURCES.md). There is no target number of items: another talk needs to add an idea, a useful disagreement or a worked example.

[Suggest a resource or correction](CONTRIBUTING.md). A useful suggestion names the question it helps answer and the passage, mechanism or result that makes it worth examining.

## Rebuild the Library

Python 3.10 or newer is sufficient; there are no third-party dependencies or network calls.

```sh
python3 scripts/build_report.py
python3 scripts/build_report.py --check
```

`collections.json` registers the sources. Each source keeps its screening record under `collections/`. `core/core.json` holds the core ideas and `core/links.json` records which items serve which ideas. The builder combines them into `index.html` and `report.json`.

See [Adding a source](templates/data-format.md) for the data layout. New sources appear in the same Library and filter.

## Methodology

My objective is to understand the nature of intelligence and the mathematical structures that make learning possible. I assume a working knowledge of linear algebra, probability and calculus. I am looking for explanations I can reason through and test, across different approaches to intelligence.

### Questions I return to

- **The world:** Which measurable properties of the data that real processes produce make them learnable by feasible computation, and which real data lack them?
- **The selection:** Among the many explanations that fit the same data, which does a learning procedure reach, and in what language is that one the simple one?
- **The price:** How general can a feasible learner be, and what does built-in structure buy as data and computation grow: nothing in the end, a constant, a faster rate, or the difference between possible and impossible?
- **The reach:** What is present in data, or in what a system already knows, yet out of reach of feasible computation, and what does a system gain by computing on what it already has?
- **The rule:** When does a learner that has seen finitely many cases end up with a description that stays right on cases unlike any it saw, and must the form of that description be given or can it be learned?
- **The source:** How much more can a learner come to know by acting, asking or being taught than by watching, and what of that can never be recovered from more watching?
- **Laws or anatomy:** Is there a short list of measurable quantities that predicts what a learner will learn, and at what cost, across different materials and procedures, or is each kind of learner a separate anatomy?

These guide selection. They are not a requirement that every episode address every question. The current Library items were screened on 21–22 November 2026 against an earlier set of seven questions, which these replaced on 26 November 2026; the git history keeps the earlier set.

### The filter: does it earn a place?

I start with the publisher’s own summary, description, chapter headings, notes and references. I record the publication date, the inventory date and the version being considered. Alternate edits and duplicate uploads are kept distinct from genuinely different contributions.

The decision is one of:

- **High priority:** a concrete mechanism, discriminating experiment or substantial competing explanation directly bears on the research questions. Only these enter the Library.
- **Medium priority:** promising context or a potentially useful application, with a less specific contribution to those questions.
- **Skip:** a clear mismatch or a duplicate whose contribution is already represented.
- **Insufficient information:** the available metadata does not justify a place.

I record what the publisher promises, why that matters and the question a closer look must settle. References are leads to inspect, not evidence that the linked work has been read.

### The core

The [core](core/README.md) was built separately, from each field’s own account of its foundations, the founding claims of 27 schools of thought and 47 open questions from recognised lists. Its page says how the first tier was chosen and what was checked.

### Revising a judgment

I want corrections tied to a passage, equation, experiment or source. New snapshots receive explicit dates and a record of additions; an old snapshot is never presented as current coverage.
