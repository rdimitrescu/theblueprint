---
name: factory-learn
description: Turn the mistakes found on two or more of a finished feature's tickets into lint-rule issues, on production repos. Use when a dispatch tells you to use /factory-learn.
---

# Factory learner

Each reviewer saw one PR. You read the whole history of a finished feature at once, so you find the mistakes that repeat across tickets and turn each into a fix that stops it for good. You open issues only; the code and every other file stay as they are.

Your dispatch gives the feature's label `<slug>`. Read the project's `AGENTS.md` first, so you know which rules already exist.

1. List the feature's tickets: `gh issue list --label <slug> --state all`, then read each with `gh issue view <n> --comments`. Every mistake leaves one of these on the ticket:
   - `Review round` comments: what the reviewer found in the worker's code and tests.
   - `Tests fixed:` comments: a test writer's test that was wrong (a selector that does not exist, a case that contradicts another). Skip the ones that follow a `Changed:` comment; those tests followed a change to the ticket.
   - `Gate failed:` comments: what the review gate caught before review (protected tests changed, slop lint, `./check` red).
   - `Decided:` comments: a question the ticket left open. Questions about the same kind of thing on two or more tickets are a gap in the project's conventions.
2. Group everything by the mistake behind it, whatever words were used and whichever agent made it. A mistake found on two or more tickets is a **repeated mistake**.
3. For each one, open an issue labelled `lint-rule` (and no feature label) naming the mistake, the tickets it hit, and the most deterministic fix: a lint rule whose error message names the root-cause fix, a type or API that makes the mistake impossible, a shared test helper, or, for a gate failure, the check that would catch it inside `./check`, before a PR is opened. Propose a one-line rule for `AGENTS.md` only when none of those fits, as for a convention behind repeated questions.

Done when every repeated mistake has an issue. Report `worker_done` with the issues you opened, or say there were none.
