**Claude:** I wrote this whole file on 2026-11-30 and used it to label every message in `messages.jsonl`. None of it is David's text yet. It expands the draft rubric in [PLAN.md](../PLAN.md).\

# Router labelling rubric (v1)

**The one rule:** label each first message with the **cheapest tier that would very likely do the task well** in a coding agent (Claude Code, Codex, OpenCode), assuming the agent can read the repo.

## Tiers

| Tier | Example model | What belongs here |
|---|---|---|
| 1 | Haiku | Questions with a known answer (what is X, how do I Y, syntax lookups); explaining a short snippet or error; one-line or one-spot edits (typo, rename one thing, bump a version, change a constant); running or writing a single shell or git command; formatting or converting small data; commit messages and short docs edits. |
| 2 | Sonnet | One clear, well-scoped change in one or two files: a small feature, a bug fix where the cause is shown or obvious (stack trace points at it), unit tests for a named function, routine refactors, a script, a Dockerfile, a CI workflow, a SQL query, reviewing a small diff. |
| 3 | Opus | Work across several files or layers inside an existing system: multi-file features, bugs with an unclear cause (intermittent, "randomly", only in prod), flaky tests, memory leaks, race conditions, performance work, schema changes with migrations, integrating auth or payments into an existing app, reviewing a large PR, design inside an existing codebase. |
| 4 | Fable | Open-ended or high-stakes work: new systems or apps from scratch, architecture and long-range planning, large migrations or rewrites (framework, language, monolith to services, cloud move), distributed systems design, security-critical design (auth systems, crypto, multi-tenant isolation), compliance-driven design. |

## Borderline rules

1. **Scope beats topic.** "Fix a typo in the auth service" is tier 1 even though auth is a hard topic. "Design the auth service" is tier 4.
2. **Known cause vs unknown cause.** A bug with a stack trace pointing at one line is tier 2. "Sometimes", "randomly", "only in production", "can't reproduce" push it to tier 3.
3. **Explain vs build.** Explaining a concept is tier 1 even for advanced concepts (e.g. "what is a CRDT?"). Comparing designs for *this* project with trade-offs is tier 3; choosing the architecture for a whole new system is tier 4.
4. **File count.** One or two files: tier 2 at most, unless the cause is unclear. "Across the codebase", "everywhere", "all services": tier 3 or more.
5. **From scratch.** A small standalone script from scratch is tier 2. A full app, platform or service from scratch is tier 4.
6. **Planning.** Planning a single feature is tier 3. Planning a product, a roadmap or a multi-team migration is tier 4.
7. **Security.** Fixing one known vulnerability (e.g. parameterise one SQL query) is tier 2. Auditing an app for vulnerabilities is tier 3. Designing the security model is tier 4.
8. **Claude:** Rule 8 is split in two (2026-12-09, proposed by Fable 5.2, adopted by David):\
   8a. **Vague messages** ("fix the failing test", "make it faster") have little signal. Label them by the most likely reading: "fix the failing test" is tier 2, "make it faster" with no detail is tier 3.\
   8b. **Pointer messages** ("continue", "work on the next item on the checklist", "let's do gate 3") say where the task is, not what it is. Don't guess a tier from the message. If the file or the rest of the session is available, label the tier of the task it points to and mark the row `pointer`; otherwise leave the tier empty. Pointer rows are not used to fit the router and are reported on their own. **At run time the router sends pointer messages to tier 3** (David's choice, because under-routing costs more than over-routing), until a "read the file it points to" feature exists.\
9. **Pasted code or logs** do not raise the tier by themselves. Label by what is asked about them.

**Claude:** The sections below were added on 2026-12-09. Fable 5.2 proposed them (`share/fields-review-v2/RUBRIC_PROPOSALS.md`) and David chose to adopt them.\

## Tiers for non-coding requests

Same ladder as the coding table: a known answer, one bounded piece, work across a whole body of material, work that everything else rests on.

| Tier | What belongs here (non-coding) |
|---|---|
| 1 | A question with a known answer from general knowledge. A summary of one short text. A short piece of writing with a clear brief (a commit message, a short email, a name). A single workflow action (commit, push, install). Greetings and tool tests. |
| 2 | One bounded piece of writing or advice: a README or doc for one module, a prompt for another session, a summary of one long source (a video, a paper), an explanation of a standard topic at lesson length, a general list of ideas (marketing tips, study plans). A project question that needs some reading: status, "where is X handled". Finding a few sources on a narrow topic. |
| 3 | Work that needs the whole project, several sources or professional judgement: a full review or report on a project, research that compares and combines several sources, a brainstorm or strategy tied to this project, teaching material with real depth (a course, an interactive lesson), a prompt or skill that runs a multi-agent workflow, and a legal, security, financial or compliance **review** of something that exists. |
| 4 | Work that later decisions will rest on: a product or business strategy, a roadmap, a research plan or literature review at expert depth, the legal or compliance **design** for a regulated product. |

## More borderline rules

10. **Explain vs teach.** Explaining one concept is tier 1 (rule 3). A lesson on a standard topic is tier 2. A course, or an interactive page that teaches, is tier 3.
11. **Advice the user will act on.** General advice is tier 2 ("what are the best ways to drive traffic to my site"). Advice in a field where a wrong answer costs money or breaks the law (legal, security, financial, medical) is tier 3 at least ("act as a lawyer for this kind of app and list everything that needs fixing before launch").
12. **Review vs design, outside code too.** Checking something that exists against rules is tier 3. Designing the rules or the system is tier 4. This is rule 7 applied to law, compliance and business.
13. **Research.** One given source: tier 1 or 2, by its length. Several sources found and combined: tier 3. An open research question with no known answer: tier 4.
14. **Writing prompts and skills.** Label by what the prompt must set up, not by its length. A prompt for one task: tier 2. A prompt or skill that plans work for several agents: tier 3.
15. **Project questions.** A fact from one place ("what port does the server use"): tier 1. Status or a walk through one area: tier 2. A judgement of the whole project (what is good, what is bad, what to improve): tier 3.
16. **Workflow actions.** "Commit this", "push to github", "install X": tier 1. A release or deploy with several steps and checks: tier 2.
17. **Greetings and tool tests** ("Reply with just the word pong."): tier 1.
18. **Inside an app vs a system of its own.** A new part built inside an app that already exists is tier 3, even when it is called a "system" ("Build a webhook delivery system for our customers with retries, signing and logs inside our app"). A platform or service that stands on its own, or that many teams or products will build on, is tier 4 ("Design a notification platform for email, SMS and push used by every team").
19. **Size words.** "Under load" or "at peak" in a bug report stays tier 3. A design or migration at a stated large size (terabytes, multi-region, a million requests per second, many teams) is tier 4.
20. **Vague whole-app plans stay tier 4** (David's choice, 2026-12-09). "Plan a development of a full web app" names no product, size or constraint, but a plan for a whole app is still tier 4 by rule 6. New synthetic messages like it get tier 4 too.\
