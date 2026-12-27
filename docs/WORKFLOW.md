# Factory workflow

How one feature goes from an idea to `main`. The procedures live in the skills: [`/factory-plan`](../skills/factory-plan/SKILL.md), [`/factory-test`](../skills/factory-test/SKILL.md), [`/factory-work`](../skills/factory-work/SKILL.md), [`/factory-review`](../skills/factory-review/SKILL.md) and [`/factory-learn`](../skills/factory-learn/SKILL.md). This page is the map.

![Factory workflow](diagrams/factory-workflow.png)

## New projects

The planner's first question on any project is its repo type: prototype (speed over perfection) or production (must be maintainable). The answer goes into the project's `AGENTS.md`, and workers and reviewers set their depth by it.

Before the first feature, the planner runs [`/factory-bootstrap`](../skills/factory-bootstrap/SKILL.md): a grilling on scope, stack and tools, then `PROJECT.md`, a real `./check` and a base the human merges. After that, several people can each run a feature at once.

## Roles

The models come from the project's `factory.yml`.

- **Planner** (main model, high effort): the only agent the human talks to. Grills the human, writes the spec and tickets, starts test writers, workers and reviewers, runs the review gate, relays reviews, merges approved ticket PRs, and opens the final PR. Mid-build it brings workers' questions to the human and carries the human's answers and changes back, recording each on the ticket. A worker builds its own pick while it waits, so a question holds back only the merge, never the PR or its review. On production repos it then starts the learner.
- **Learner** (main model, medium effort, production repos only): once a feature is finished, reads every ticket's reviews, wrong-test fixes, gate failures and decided questions, and turns every mistake found on two or more tickets into a `lint-rule` ticket for the next feature.
- **Test writer** (secondary model, medium effort, production repos only): before a ticket's worker starts, reads the tests that already cover the area, then extends them or adds new ones for the ticket's acceptance criteria and the edge cases that matter, skipping anything already proven, and confirms the new tests fail for the right reason. It tests only through the ticket's doors (existing interfaces, and new ones the planner names with their exact signatures), so the worker designs all the code behind them; cases that need that code are left for the reviewer, who builds on the same files. A ticket with no new behaviour (a `./check` fix, a `lint-rule` ticket, a pure refactor) skips it. The worker may not change these tests, so a different model from the one writing the code decides when the ticket is done.
- **Worker** (main model, medium effort): builds one ticket until `./check` is green: on production repos it makes the test writer's tests pass, on prototypes it writes one happy-path test per acceptance criterion itself. It then walks the app in a browser when the diff changes what renders and opens a PR.
- **Review gate** (a script, no model): before each review and again before each merge, the planner runs `review-gate.sh` in the worker's workspace. It checks the branch is pushed and up to date with the base, no one but the test writer or a reviewer changed their tests, [Hallmark](https://github.com/Nutlope/hallmark)'s slop linter finds nothing blocking on the UI lines the PR changes, and `./check` passes. Mechanical checks stay out of the agents, so every model step is judgement. `setup-machine.sh` fetches only the linter, not the Hallmark skill.
- **Reviewer** (secondary model, medium effort): judges the PR: reuse and code placement, performance, standards, the spec, bugs and security. It cleans up comments, walks the app when the diff changes what renders, adds its own tests, then approves or sends the PR back. The reviewer is Gemini so that reviews don't use the human's Claude usage. A planted-bug test in December 2026 found Gemini caught as many bugs as a Claude reviewer (9 of 9 each) at about twice the time, so keep it on Gemini. When Gemini hits its usage limit, the planner restarts that test writer or reviewer on the `fallback` model (Claude Sonnet) until the human says the limit has reset. When a worker stops, the planner starts nothing new and asks the human. `setup-machine.sh` starts Antigravity in auto mode, so the reviewer runs without prompts, and installs a hook that blocks any merge or push into `main`. Auto mode still refuses the odd command it judges risky; the reviewer then stops and waits, so look at its terminal when a review takes over 10 minutes.

## The loop

![Testing one ticket](diagrams/ticket-testing.png)

Production: test writer → worker → `./check` → review gate → reviewer. Prototype: worker → `./check` → review gate → reviewer. On success the ticket moves forward; on any failure it goes back to the worker. After the third rejection the planner escalates to the human.

## After a run

`/factory-report` measures a finished or live run from Orca's tasks, the agents' transcripts, Antigravity's store and GitHub: time and tokens per agent, cache hit rate, tool time, gaps while the machine slept, how many agents ran at once, and the critical path. The planner turns those numbers into the bottlenecks and the changes for the next run.

## GitHub state

Every issue of a feature carries the feature's label, named after the feature itself (for example `checkout`, not `feature:checkout`). The spec is the parent issue; each ticket is a sub-issue.

| Label | Set by | Meaning |
| --- | --- | --- |
| `ready` | planner | ticket published, waiting for its blockers |
| `in-progress` | planner | a test writer or a worker is on it; a `Tests ready` comment marks the hand-over |
| `in-review` | worker | PR open, `./check` green |
| `changes-requested` | planner | the latest review comment lists what to fix |
| `approved` | planner | to-main mode only: waiting for the human to merge into `main` |
| `escalated` | planner | three rejections, the human decides |
| `lint-rule` | reviewer, learner | a new ticket: turn a "never do X" comment, or a mistake found on two or more tickets (production repos), into a lint rule, type or test |

A closed ticket is merged. Each review comment starts with `Review round <n>`, so a restarted planner can count rounds from GitHub alone.

## Branches

- Feature-branch mode: the planner pushes `feature/<slug>`, ticket PRs merge into it, and the human checks and merges `feature/<slug>` into `main`.
- To-main mode (`init-project.sh --to-main`): ticket PRs target `main`. The reviewer approves, the gate passes, and the human merges each approved PR.
