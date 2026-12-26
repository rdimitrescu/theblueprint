# theblueprint

A reproducible AI software factory. You describe a feature to one planner agent. It turns the feature into GitHub issues, runs a Claude worker on each one (on production repos, after Gemini has written its tests), and puts every PR through automatic checks and a review by Gemini, a second model. You check the result and merge it into `main`.

![Factory workflow](docs/diagrams/factory-workflow.png)

## Start

1. `./setup-machine.sh [--max-workers N] [--test-slots N]`: once per computer. Checks the tools, installs the npm ones, fetches the pinned upstream skills, links every skill for Claude and Gemini, starts Gemini in auto mode behind a hook that blocks merges into `main`, and stores how many workers run at once (default 6) and how many of them may run tests at once (default one per 6 GiB of RAM beyond 6).
2. `./init-project.sh <repo> [--to-main]`: once per repo. Adds the agent rules, `./check`, `./setup`, `factory.yml`, the ask-before-merge hook and the GitHub labels. Never overwrites an existing file. With `--to-main`, ticket PRs target `main` instead of a feature branch.
3. Open Claude in the repo, name the chat `Planner`, and use the `/factory-plan` skill. A new project is bootstrapped first: a grilling on scope, stack and tools, then a base your colleagues can work on in parallel.

The flow, roles and labels are described in [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Prototype or production

The planner first asks which one the repo is, and every agent sets its depth by the answer:

- **Prototype**, speed over perfection: workers write their own happy-path tests, and the reviewer sends back only bugs, security holes and unmet acceptance criteria.
- **Production**, built to be maintained: before each worker starts, a Gemini test writer writes the ticket's tests, edge cases and error paths included, and the worker builds until they pass without changing them. The reviewer checks everything. After each feature a learner (Claude, medium effort) reads all its reviews, and every mistake found on two or more tickets becomes a `lint-rule` ticket (a lint rule, type or test that stops it for good), built with the next feature.

## Layout

- `AGENTS.md`: rules every agent follows (commits, comments, merging). Copied into each project.
- `skills/`: `/factory-bootstrap`, `/factory-plan`, `/factory-test`, `/factory-work`, `/factory-review`, `/factory-learn`, `/factory-report`, plus the helpers they use: `/website-design`, `/excalidraw`, `/convert-documents-to-markdown`.
- `templates/`: the files `init-project.sh` copies into a project, including `factory-lib.sh` with the checks for Go, Node/TypeScript (React, Vite, Astro), Python and C.
- `tools/`: the CLI tools agents need, and how to install them.
- `docs/`: the workflow and its diagram.

Keep everything short: every line here ends up in some agent's context.
