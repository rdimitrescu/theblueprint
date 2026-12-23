# theblueprint

A reproducible AI software factory. You describe a feature to one planner agent. It turns the feature into GitHub issues, runs a Claude worker on each one, and puts every PR through automatic checks and a review by Gemini, a second model. You check the result and merge it into `main`.

![Factory workflow](docs/diagrams/factory-workflow.png)

## Start

1. `./setup-machine.sh [--max-workers N]`: once per computer. Checks the tools, installs the npm ones, fetches the pinned upstream skills, links every skill for Claude and Gemini, and stores how many workers run at once (default 6).
2. `./init-project.sh <repo> [--fast]`: once per repo. Adds the agent rules, `./check`, `./setup`, `factory.yml`, the merge guard and the GitHub labels. Never overwrites an existing file. With `--fast`, ticket PRs target `main` instead of a feature branch.
3. Open Claude in the repo and use the `/factory-plan` skill. A new project is bootstrapped first: a grilling on scope, stack and tools, then a base your colleagues can work on in parallel.

The flow, roles and labels are described in [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Layout

- `AGENTS.md`: rules every agent follows (commits, comments, merging). Copied into each project.
- `skills/`: `/factory-bootstrap`, `/factory-plan`, `/factory-work`, `/factory-review`, plus the helpers they use: `/website-design`, `/excalidraw`, `/convert-documents-to-markdown`.
- `templates/`: the files `init-project.sh` copies into a project, including `factory-lib.sh` with the checks for Go, Node/TypeScript (React, Vite, Astro) and Python.
- `tools/`: the CLI tools agents need, and how to install them.
- `docs/`: the workflow and its diagram.

Keep everything short: every line here ends up in some agent's context.
