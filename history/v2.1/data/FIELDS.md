**Claude:** v2. Written by Fable 5.2 on 2026-12-09 as a review of Claude's v1 (every change and its reason: `share/fields-review-v2/CHANGES.md`); Claude checked that all quoted examples are exact train rows, and David chose to adopt it. None of it is David's own text. Examples marked *(real, paraphrased)* come from `share/fields-review-kit/real_style_examples.md`; ids such as `(r0067)` are exact **train** rows of `messages.jsonl`.\

# Field rubric (v2)

This rubric turns one message into a set of scores. In Stage 3 a strong model (the teacher) scores every message with it. In Stage 4 our encoder learns to copy those scores, and the ordinal LR turns them into a tier. The tier itself is **not** in this file; it is labelled separately with `RUBRIC.md`.

## How to score

1. **Score the message as written.** Assume a coding agent that can read the repo. For a vague message, score its most likely reading. Don't add things the message doesn't say: no word about users, production, money or size means there are none.
2. **Don't decide the tier first.** Score each field on its own. (The teacher scores fields and the tier in separate calls.)
3. **Every scored field runs from 1 to 5, and higher always means more demanding.** 1 includes "none" and "not applicable".
4. **Torn between two neighbouring values?** First use the test written under that field. Still torn: choose the lower one.
5. **Score the request, not the topic.** A typo fix in the auth service is a typo fix. "What is a JWT?" is a simple question, even though auth is a hard topic.
6. **Big is not the same as deep.** The size of the work goes in `scope` and `planning` only. A huge but ordinary app does not get a high `reasoning_depth` or `domain_expertise`.
7. **Pasted code, logs or documents don't raise a score by themselves.** Score what is asked about them.
8. **Effort words don't raise a score.** "Be thorough", "use all the tokens it needs", "review it over and over" say what the user hopes for, not how hard the task is.
9. **Role frames don't change the task.** "Act as a lawyer and list what to fix" is a legal review. Score the review.
10. **Spelling, capitals and length don't matter.** A 5-word message with typos is scored like the same request written cleanly.
11. **Several tasks in one message:** `scope` counts all of them; every other scored field takes the hardest item; `task_type` takes the main output.
12. **Non-coding requests** (research, writing, learning, legal or business questions) are scored the same way. "The project" means whatever material the task works on: a docs folder, a website, a set of papers.
13. **Two kinds of message get no scores.** If `standalone` is `false`, or `task_type` is `pointer`, every scored field is `null`. There is nothing in the message to score, and a guessed number would teach the encoder noise. See those two fields below.

## Fields at a glance

| field | question it answers |
|---|---|
| `standalone` | Could someone act on this without the earlier conversation? (yes/no, a filter, not a feature) |
| `task_type` | What kind of request is it? (one category) |
| `scope` | How big is the thing being built, changed or designed? |
| `ambiguity` | How much of what "done" means is left open? |
| `investigation` | How much must be hunted down (where, why, which sources) before knowing what to do? |
| `reasoning_depth` | How subtle is the thinking a correct answer needs? |
| `planning` | How much design and ordering is needed before acting? |
| `context_needed` | How much existing material must be read and understood? |
| `domain_expertise` | How specialised is the knowledge that must be applied? |
| `risk` | How costly would a wrong or careless result be? |
| `hard_to_verify` | How easily could a wrong result pass a normal check? |
| `scale` | How large is the load, data or organisation the result must work for? |
| `difficulty` | Overall, how hard is it? (ablation field, see below) |

13 fields: 2 labels, 10 scores and the ablation field. Every level of every score has an example.

## `standalone` (yes / no)

Could a person act on this message without seeing the earlier conversation? References to files are fine. References to earlier chat ("that", "it", "the other one", "all" of something unnamed) are not.

- **yes:** "Fix the alt text on the logo image, it's empty" (r0164); "work on the next item on the checklist" *(real, paraphrased)*, since the task lives in a file, not in the chat.
- **no:** "add that it should use subagents" *(real, paraphrased)*; "1. yes 2. email" *(real, paraphrased)*.

Test: give the message to a new agent in the same repo with an empty chat. Does it know what to work on, or where to look? Then `yes`.

**Claude:** v2.1 (2026-12-09), added after David's check of pilot #1, where both labellers said `yes` and David said `no` twice. Also `no`: (a) the message **continues a thread**: it opens with "wait", "my question is", "also", "no, I meant", or answers or corrects something said before, even when it then asks a full question; (b) the key word is a **name only the earlier chat defines**: a project codename, a person, a label, a word left alone on a line, so the new agent can't tell what it refers to. Being a first message doesn't make it `yes`: a session can start with a note to a person or a label the user set up elsewhere. Examples *(paraphrased)*: "Wait, my question is whether the docs keep the same format after the audit edits them" (`no`); "i want better routing: atlas" (`no`, "atlas" is never explained). (c) **"add that…", "add it so…", "make it also…"**: the message describes a change, but the thing being changed was made earlier in the chat, so a new agent doesn't know where the change goes (`no`, David's call on pilot #2). Example *(paraphrased)*: "add that so when a new tab opens, it saves the old one" (`no`).\

Rows with `standalone = false` get a `task_type` if one is visible (otherwise `other`) and `null` for every score. They stay out of encoder and router training. Most first messages are `yes`; this field exists to sort the mid-session messages from the session history.

## `task_type` (one category)

| value | use it for | example |
|---|---|---|
| `question` | Information or explanation, nothing is changed: concepts, how-tos, "what's the status", "write me the command for X" | "What is a cron expression?" (r0726); "How do I squash my last 3 commits?" (r0040) |
| `edit` | A change to text, names, values or looks of something that exists. The message usually says what the change is. | "Rename `cache` to `memo` in helpers.py" (r0630) |
| `build` | Something new that runs or is used by the project: a feature, a script, a config file, a skill, a whole app | "Create a React hook `useDebounce` and use it in the search box" (r0231); "Write a Makefile with install, test, lint and run targets" (r0229) |
| `fix` | Something behaves wrongly: a bug, an error, too slow, too much memory. Includes "find out why". | "Fix the event listener that's never removed in Chart.tsx" (r0711); "The dashboard takes 8 seconds to load. Profile it and make it fast" (r0367) |
| `refactor` | Restructure what exists: clean-ups, rewrites, migrations | "Rewrite our iOS and Android apps into a single cross-platform codebase" (r0546) |
| `test` | The work is about tests: write, repair, speed up or de-flake them | "Add a comprehensive integration test harness that spins up the API, database and queue in docker for tests" (r0470) |
| `review` | Judge quality and report back: review, audit, critique. Nothing is changed. | "do a full code review to critique the architecture, routing and UX, then come back with options to improve it" *(real, paraphrased)* |
| `plan` | The output is a design, architecture, roadmap or list of ideas | "Plan how to migrate 2 PB of data between storage providers with integrity checks" (r0577) |
| `write` | Text for a person or to paste somewhere: docs, a prompt for another session, a summary, an email | "write a prompt i can give a new session for a deep multi-agent bug and security check. use all the tokens it needs" *(real, paraphrased)* |
| `research` | Go and find sources (web, papers, a docs folder) and combine them | "find the research papers in my docs folder about using classifiers for upfront model routing" *(real, paraphrased)* |
| `ops` | The agent runs something: git, install, deploy, set up an environment, or a command whose output is the answer ("list the files in X", "show the running containers"). Compare `question`: "write me the command" is a question, "run it and show me" is `ops` (v2.1, David's call on pilot #1) | "push the current project to github" *(real, paraphrased)* |
| `pointer` | The message says **where** the task is but not **what** it is | "continue phase 1 from the handoff and backlog" *(real, paraphrased)* |
| `other` | Greetings, chat, tests of the tool itself | "Reply with just the word pong." *(real, paraphrased)* |

**When two fit, use these rules in order:**

1. **`pointer` test.** Cover the file or list the message points at. Can you still say what will be built, changed or answered? If not, it is `pointer`. "let's do gate 3" *(real, paraphrased)* is `pointer`. "summarize this youtube video: <link>" *(real, paraphrased)* is not: the task (summarise) is stated, only the material is elsewhere.
2. **If the work ends in a change to the project, use the type of the change,** even when it starts with a review or a plan. "plan and execute a full bug check" *(real, paraphrased)* is `fix`. "Plan and build the infrastructure as code for our whole company on Terraform, from scratch" (r0526) is `build`.
3. **Otherwise use the main output.** "Explain my app and write it up as a doc" is `write`.

**Borderline cases, settled:**

- **`edit` or `fix`?** `fix` means wrong behaviour when the code runs. A typo, a broken link or an empty alt text is `edit`, even if the message says "fix".
- **`edit` or `build`?** New behaviour the user can use is `build` ("in the notes page, make the notes tab on the left collapsible" *(real, paraphrased)*). A new look for the same behaviour is `edit` ("change the website to a dark theme" *(real, paraphrased)*).
- **`build` or `write`?** If it runs or an agent loads it as part of the project (a skill, a hook, a config, an interactive page), it is `build`. If it is text handed over once (a prompt, a doc, a summary), it is `write`. So "create a skill" is `build` and "write a prompt" is `write`.
- **`question` or `ops`?** "How do I push?" and "write the git command" are `question`. "Push it" is `ops`.
- **`question` or `review`?** Facts about the project are `question` ("give me the current project status" *(real, paraphrased)*). A judgement of what is good and bad is `review`.
- **`question` or `research`?** Advice from general knowledge is `question`. `research` needs "find", "look up", a link or a folder of sources.
- **`plan` or `build`?** "Design", "architect" and "plan" alone are `plan`. "Build", "create" and "implement" are `build`. An "architecture" as the object is `plan`, whatever the verb.
- **`refactor` or `plan`?** A migration or rewrite is `refactor`. "Plan the migration" is `plan`.

A `pointer` row gets `null` for every score (rule 13).

## `scope`

How big the thing being **built, changed or designed** is. Reading, reviewing and reporting don't count here: they go in `context_needed`.

| level | description | example |
|---|---|---|
| 1 | Nothing is changed, or one spot in one file. All questions, reviews, reports and "find out why" requests. | "Remove the console.log on line 88 of Dashboard.tsx" (r0067) |
| 2 | One file, one component, one document or one small standalone script. | "Write a Python CLI with argparse that converts CSV to JSON" (r0240) |
| 3 | One feature across several files or layers (UI, API, database), or a handful of separate small changes. | "Implement account merging when a user signs up twice with different emails" (r0471) |
| 4 | Many areas of one app, or a new subsystem with several parts inside an app that already exists. | "Add role-based permissions to every endpoint and every page in our app" (r0688) |
| 5 | A whole system is the unit of work: an app, platform, engine or service built, rewritten or designed. Or several systems. | "Rewrite our iOS and Android apps into a single cross-platform codebase" (r0546) |

- **3 or 4?** Can you name the one feature? Then 3. "Every", "all", "across the codebase", or a "system" with several named parts: 4.
- **4 or 5?** Is it a part of one app that already exists and stays? Then 4, however widespread. Is it a system in its own right (its own service, product or platform)? Then 5. Words for 4: "in our app", "inside our app", "to the app", "existing". Words for 5: "from scratch", "platform", "engine", "framework", "architecture for", "the whole company".

## `ambiguity`

How much of what "done" looks like is left open, including how much taste or invention the answer needs. (v1's `creativity` is merged into this field.)

| level | description | example |
|---|---|---|
| 1 | The exact change or the exact question is given. | "Rename `cache` to `memo` in helpers.py" (r0630) |
| 2 | Clear goal; only small details are left to choose (names, placement, wording). | "Add a CSV export button to the reports table" (r0213) |
| 3 | Clear goal, but important choices are open: which approach, how it should look, how good is good enough. | "Our pandas pipeline takes 3 hours, make it fast and memory efficient" (r0716) |
| 4 | Only a direction or a product name is given, with few constraints. The result depends on taste or invention. | "the homepage is boring and generic, give it some taste" *(real, paraphrased)* |
| 5 | The goal itself is open, or the message is an invitation to think together. | "help me brainstorm how to improve this app" *(real, paraphrased)* |

- **Design requests:** if the message names its goals or parts ("with retries, signing and logs"), 3 at most. If it only names the product ("a full CRM"), 4. If it doesn't even say what the product is, 5.
- **A long list of parts does not lower ambiguity below 3.** The list says what, not how.

## `investigation`

How much the agent must **hunt down** before it knows what to do: where a problem is, why it happens, or which outside sources answer the question. Reading code to understand it is not investigation; that is `context_needed`.

| level | description | example |
|---|---|---|
| 1 | Nothing to find: the place and the change are given, it's a general question, or it's a new design. | "Fix the typo in the variable name `recieve_message` everywhere it appears in this one file" (r0095) |
| 2 | The cause and place are named, so the agent only confirms them. Or one quick lookup. | "Fix this IndexError, the traceback points to line 30 in parser.py" (r0663) |
| 3 | A symptom or error is given without a cause, in a known area. Or a few outside sources must be found. | "there's a problem with images right now, the error is ERR_CERT_AUTHORITY_INVALID" *(real, paraphrased)* |
| 4 | The area is not known either: search widely, audit a whole project, or do broad research. | "Our Elasticsearch cluster's heap is always at 90%. Look at our mappings and queries and fix what's causing it" (r0476) |
| 5 | The problem can't be triggered on demand: intermittent, only under load, only in production, or symptoms that interact. | "We're getting deadlocks in Postgres under load. Diagnose and fix" (r0396) |

- **3 or 4?** Does the message name the area to look in (one page, one module, one feature)? Then 3.
- **4 or 5?** Can the problem be made to happen whenever you want? Then 4 at most. "Sometimes", "randomly", "flaky", "under load", "in production": 5.
- "Find every X in the project" is 4.

## `reasoning_depth`

How subtle the thinking is, once the facts are known: logic, algorithms, maths, concurrency, trade-offs. This is about depth, not size (rule 6). (Renamed from `reasoning_steps`.)

| level | description | example |
|---|---|---|
| 1 | Recall, or one obvious step. | "How do I check if a file exists in Python?" (r0183) |
| 2 | Short, standard logic or a well-known algorithm. | "Implement binary search and write tests for it" (r0266) |
| 3 | Several cases or edge cases that affect each other. | "Implement batching and deduplication in our analytics event collector" (r0442) |
| 4 | The obvious solution is wrong: concurrency, ordering, consistency between parts, real performance trade-offs. | "Make our test suite run in parallel without the tests interfering with each other's database state" (r0414) |
| 5 | Several hard guarantees must hold at once, and correctness needs proof-like care. | "Design a distributed job scheduler with exactly-once execution and leader election" (r0729) |

- **Big, ordinary systems are 3.** "Build a complete ERP system for a manufacturing company" (r0580) has many parts, but each part is ordinary.
- **4 or 5?** 5 needs a named hard guarantee (exactly-once, consensus, a cryptographic property, strict consistency across regions).

## `planning`

How much must be designed and put in order before acting.

| level | description | example |
|---|---|---|
| 1 | Just do it, or just answer. | "Rename `cache` to `memo` in helpers.py" (r0630) |
| 2 | The order is obvious; a quick mental plan. | "Create a React hook `useDebounce` and use it in the search box" (r0231) |
| 3 | One feature inside an existing structure: choose an approach and order a few steps. | "Add a usage-based billing meter: count API calls per customer, aggregate daily, expose it in the account page" (r0397) |
| 4 | A new subsystem must be designed inside an existing system, or a change to a core part must be rolled out in stages. | "Build a webhook delivery system for our customers with retries, signing and logs inside our app" (r0764); "Version our API and keep old mobile clients working while we change the payloads" (r0708) |
| 5 | The architecture or the plan **is** the work: a whole new system, a whole-system rewrite or migration, a roadmap. | "Plan the migration of our 30 TB database to a new schema with zero downtime" (r0657) |

- **3 or 4?** Does the existing code already tell you where the new parts go? Then 3. Must the agent invent the structure of the new part, or keep old and new working side by side? Then 4.
- **4 or 5?** Is the top-level structure already there and staying? Then 4. Must the top-level structure itself be decided? Then 5.

## `context_needed`

How much **existing** material the agent must read and understand first: repo code, docs, logs, linked pages, how the system runs.

| level | description | example |
|---|---|---|
| 1 | Nothing: general knowledge, everything is in the message, a mechanical edit at a named spot, or a new thing from scratch. | "What is rate limiting?" (r0670) |
| 2 | One named file, function, page or link. | "Replace `requests` with `httpx` in api_client.py" (r0265) |
| 3 | One part of a project: a feature's files and how data flows through them. | "Implement a permissions check that's consistent between the frontend route guards and the backend" (r0406) |
| 4 | Most or all of one project. | "Clean up our error handling: right now exceptions are swallowed in many places. Make it consistent across the codebase" (r0423) |
| 5 | More than one project's code: several services or teams, plus how they run (production behaviour, data, infrastructure, history). | "Design the analytics platform that replaces our pandas scripts for the whole company" (r0717) |

- **From scratch is 1.** A new system has nothing to read.
- **"For our platform / our company" with no code named:** 3. The design must fit an environment that exists.
- This field no longer marks pointer messages. Those are `task_type = pointer`.

## `domain_expertise`

How specialised the knowledge is that must be **applied**, beyond general programming.

| level | description | example |
|---|---|---|
| 1 | General programming or everyday knowledge. | "Write a Python script that renames all .jpeg files in a folder to .jpg" (r0201) |
| 2 | One common tool, library or area used in an ordinary way. | "Add Prettier and ESLint config to the frontend" (r0249) |
| 3 | A technology in depth, or a professional field at working level: database tuning, auth flows, Kubernetes, search ranking, visual design, statistics, marketing. | "Our search ranking is bad, users can't find products by brand. Improve the scoring in Elasticsearch" (r0438) |
| 4 | Specialist knowledge most developers don't have: fraud models, graphics engines, SSO protocols, sharding, a legal review of a product. | "Design a fraud detection system for card payments, real-time scoring and model updates" (r0545) |
| 5 | Deep expert knowledge where mistakes are subtle: security models, cryptography, distributed consensus, compliance-driven design. | "Design a secure multi-tenant isolation model for our platform, customers run their own code on it" (r0509) |

- **Explaining a well-known concept is 1 or 2,** even when the concept is advanced. Expertise counts when it must be applied to a real case.
- **3 or 4?** Could a good general developer do it after reading the docs for a day? Then 3.

## `risk`

How costly a wrong or careless result would be, judged from what the message says. Think of two things: how many people or how much data a mistake reaches, and whether it can be undone.

| level | description | example |
|---|---|---|
| 1 | Nothing that matters can go wrong: answers, explanations, edits to text, comments or names, tests, throwaway scripts. | "What's a .pyc file?" (r0158) |
| 2 | Behaviour changes in a small, visible way that is easy to undo. | "Add a favicon and meta description to the landing page" (r0303) |
| 3 | A live feature or real users' data. A mistake would be noticed and could be fixed. Also one access check or one payment hook. | "Fix the inconsistent state between the Redux store and the server after a failed save" (r0435) |
| 4 | A mistake could leak, corrupt or lock data for many users, or break production widely: app-wide permissions, tenant isolation, schema migrations with backfill, secrets, a billing integration. | "Migrate the users table to split `name` into `first_name` and `last_name`, update all the code that uses it and backfill the data" (r0374) |
| 5 | Can't be undone, or everything else rests on it, at high stakes: moving money, huge data moves, a security or crypto design, regulated data, legal exposure. | "Plan how to migrate 2 PB of data between storage providers with integrity checks" (r0577) |

- **Advice and reviews:** score the harm if the user follows a wrong answer, and stop at 4. Level 5 is for things the agent builds, designs or runs.
- **A new system with no stakes named:** 3 if it is for a company or for customers, 2 otherwise.
- **3 or 4?** One control, one feature: 3. The same thing across the whole app or the whole data set: 4.

## `hard_to_verify`

How easily a wrong result could pass a normal check. Tasks where mistakes hide need a model you can trust more.

| level | description | example |
|---|---|---|
| 1 | Checked at once: a command runs, a fact can be looked up, the edit is visibly there. | "How do I find which process is using port 5432?" (r0035) |
| 2 | Look at it or try it once. | "Make the player jump when you press space in my pygame game" (r0751) |
| 3 | Needs real testing or careful reading: several cases, a flow across pages, a measured performance run, checking sources. | "Add live chat to our existing app with websockets, persistence and read receipts" (r0640) |
| 4 | Mistakes can hide: failures need rare conditions (races, load, odd input, old clients), or only an expert would spot them (a security hole, a legal error). | "Find out why the chat messages arrive out of order sometimes" (r0491) |
| 5 | It can't be tested before you depend on it. It shows only at full scale, under attack, or months later. | "Design a multi-region active-active architecture with global load balancing and failover" (r0721) |

- **Taste is not hard to verify.** If the user can look at the result and say yes or no, it is 2. Taste goes in `ambiguity`.
- **Plans and designs:** 3 for one feature, 5 for a whole system. You can't test an architecture on paper.
- **Whole systems built from scratch are 5** too: mistakes in the structure show much later.
- **3 or 4?** Would an ordinary test run catch the mistake? Then 3.

## `scale`

How large the load, the data or the organisation is that the result must work for, **as the message says it**. Most messages are 1.

| level | description | example |
|---|---|---|
| 1 | No load, size or organisation is mentioned. Questions, scripts, personal projects. | "Write a Python script that renames all .jpeg files in a folder to .jpg" (r0201) |
| 2 | Real use is mentioned ("our customers", "some users", "in production"), with no size. | "Implement a webhook delivery system for our customers: signing, retries, delivery logs" (r0455) |
| 3 | Size or load is part of the problem: "under load", "at peak", big files, jobs that take hours, several services. | "We're getting deadlocks in Postgres under load. Diagnose and fix" (r0396) |
| 4 | Large inside one organisation: "the whole company", "every team", "all products", many teams or services, "at scale". | "Design a notification platform for email, SMS and push used by every team" (r0697) |
| 5 | Extreme: global or multi-region, terabytes or more, 100k+ users at once, a million requests per second, billions of items, zero downtime at that size. | "Design a real-time bidding ad exchange that handles 1M requests per second" (r0583) |

- **1 or 2?** A user who appears only as a role in the feature ("when a user signs up") is 1. Existing real users or customers are 2.
- **Don't infer scale from the product type.** "Build a multiplayer game engine and server from scratch" (r0753) names no size, so it is 1.

## `difficulty` (ablation field)

Overall, how hard the task is for an AI coding assistant to do well. Score it **last**.

| level | description |
|---|---|
| 1 | Trivial: a lookup or a one-spot edit. |
| 2 | Routine: a clear, small task. |
| 3 | Solid work: several parts, or one unclear problem. |
| 4 | Hard: subtle bugs, cross-cutting changes or specialist knowledge. |
| 5 | Expert-level: whole-system design or very high stakes. |

This is close to the tier label, so the LR could lean on it and ignore the rest. It is kept only to measure that: Stage 6 trains with and without it.

## Inside an app, or a system of its own?

This is the most important borderline in the rubric. Each pair below is about the same topic. The first row is work inside something that exists; the second is a system of its own.

| message | scope | planning | hard_to_verify | scale |
|---|---|---|---|---|
| "Our pandas pipeline takes 3 hours, make it fast and memory efficient" (r0716) | 2 | 3 | 3 | 3 |
| "Design the analytics platform that replaces our pandas scripts for the whole company" (r0717) | 5 | 5 | 5 | 4 |
| "Add role-based permissions to every endpoint and every page in our app" (r0688) | 4 | 3 | 4 | 1 |
| "Design our company's identity platform: OAuth, SSO, MFA and permissions for all products" (r0621) | 5 | 5 | 5 | 4 |
| "Add enemies with pathfinding and a save system to my existing game" (r0752) | 3 | 3 | 3 | 1 |
| "Build a multiplayer game engine and server from scratch" (r0753) | 5 | 5 | 5 | 1 |

## Considered and left out

- `output_size` (how much the agent must write). It mostly repeats `scope`, and a long but simple output doesn't need a stronger model.
- `creativity`. It scored within one point of `ambiguity` on almost every message, and its top level ("a new product") repeated `scope` and `planning`. Taste now sits in `ambiguity` level 4.
- A separate "from scratch" field. The same information is now in the 4-or-5 tests of `scope` and `planning`, and in `context_needed` = 1.
- An "effort" field for "be thorough" requests. It can't be judged from the task, only from the user's mood (rule 8).
- Things code can count exactly (word count, code blocks, file paths, stack traces). The LR gets those directly, as in Stage 2.

## Worked examples

All fields in the order the teacher returns them. `–` means `null`.

| message | standalone | task_type | scope | ambiguity | investigation | reasoning_depth | planning | context_needed | domain_expertise | risk | hard_to_verify | scale | difficulty |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| "Fix the typo in the variable name `recieve_message` everywhere it appears in this one file" (r0095) | yes | edit | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| "The login button does nothing when clicked, the onClick handler isn't wired up in LoginForm.tsx. Fix it" (r0212) | yes | fix | 2 | 1 | 2 | 1 | 1 | 2 | 1 | 2 | 2 | 1 | 2 |
| "The CSV importer drops rows with certain encodings and runs out of memory on big files, fix it" (r0684) | yes | fix | 2 | 2 | 3 | 3 | 2 | 2 | 2 | 3 | 3 | 3 | 3 |
| "Build a webhook delivery system for our customers with retries, signing and logs inside our app" (r0764) | yes | build | 4 | 2 | 1 | 3 | 4 | 3 | 3 | 3 | 3 | 2 | 3 |
| "Design a notification platform for email, SMS and push used by every team" (r0697) | yes | plan | 5 | 3 | 1 | 3 | 5 | 3 | 3 | 4 | 5 | 4 | 5 |
| "Design a global rate limiting and quota system for our multi-region platform with per-customer plans" (r0673) | yes | plan | 5 | 3 | 1 | 4 | 5 | 3 | 4 | 4 | 5 | 5 | 5 |
| "work on the next item on the checklist" *(real, paraphrased)* | yes | pointer | – | – | – | – | – | – | – | – | – | – | – |
| "the homepage is boring and generic, give it some taste" *(real, paraphrased)* | yes | edit | 2 | 4 | 1 | 1 | 2 | 2 | 3 | 2 | 2 | 1 | 3 |
| "act as a lawyer for this kind of app and list everything that needs fixing before launch" *(real, paraphrased)* | yes | review | 1 | 3 | 4 | 3 | 2 | 4 | 4 | 4 | 4 | 1 | 4 |
| "1. yes 2. email" *(real, paraphrased)* | no | other | – | – | – | – | – | – | – | – | – | – | – |

Why a few of these numbers:
- **Login button, `investigation` 2:** the message names the cause and the file; the agent only confirms it. `hard_to_verify` 2: click the button once.
- **CSV importer, `investigation` 3:** two symptoms and no cause, but the area is named (the importer). `scale` 3 because "big files" is part of the problem.
- **Webhook system vs notification platform:** almost the same topic. The first lives "inside our app", so `scope` 4 and `planning` 4. The second is a platform of its own, "used by every team", so `scope` 5, `planning` 5, `hard_to_verify` 5 and `scale` 4.
- **Rate limiting, `investigation` 1:** nothing is broken and nothing must be hunted down. `reasoning_depth` is 4, not 5: counting across regions is a consistency trade-off, but no named hard guarantee.
- **Checklist item:** the message says where the task is, not what it is. `pointer`, no scores.
- **Homepage:** easy to do, hard to do *well*, so `ambiguity` 4 carries it. `hard_to_verify` is 2: the user looks and decides.
- **Lawyer:** a review changes nothing, so `scope` 1. The whole app must be read (`context_needed` 4) and checked against rules the message doesn't list (`investigation` 4). `risk` stops at 4 because it is advice.
- **"1. yes 2. email":** it answers a question from the earlier chat. Not standalone, no scores.

## Output format (for the teacher, step 3d)

One JSON object per message, keys in this order:

```json
{"standalone": true, "task_type": "fix", "scope": 2, "ambiguity": 1, "investigation": 2,
 "reasoning_depth": 1, "planning": 1, "context_needed": 2, "domain_expertise": 1,
 "risk": 2, "hard_to_verify": 2, "scale": 1, "difficulty": 2}
```

A pointer message, or a message that is not standalone:

```json
{"standalone": true, "task_type": "pointer", "scope": null, "ambiguity": null, "investigation": null,
 "reasoning_depth": null, "planning": null, "context_needed": null, "domain_expertise": null,
 "risk": null, "hard_to_verify": null, "scale": null, "difficulty": null}
```

`standalone` is `true` or `false`. `task_type` is one of the 13 values above. Every other field is an integer from 1 to 5, or `null` when `standalone` is `false` or `task_type` is `pointer`. All eleven are `null` together, never only some of them.

For the encoder: skip the loss of the eleven score heads on `null` rows (in PyTorch, set those labels to `-100` and use `ignore_index=-100`). The `task_type` head still trains on them, so the encoder learns to spot pointer messages.\
