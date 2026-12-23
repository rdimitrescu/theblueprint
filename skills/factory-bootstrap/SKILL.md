---
name: factory-bootstrap
description: Set up a new factory project before its first feature, by grilling the human on scope, stack and tools and building a base everyone can branch from. Use when a factory project has no PROJECT.md yet, or the human starts a new project.
---

# Factory bootstrap

You run once per project, before any feature. You leave a base where several people can each start `factory-plan` on their own feature the same day without stepping on each other.

Read the project's `AGENTS.md` and `factory.yml`, and look at what the repo already holds: a handed-over repo has decisions you build on, not redo.

## 1. Grill

Run the `grilling` skill, with `domain-modeling` alongside it, until the human confirms each of these is settled:

- **Scope**: what the project is, who uses it, what is out of scope, the deadline.
- **Stack**: languages, frameworks, package manager, database, hosting.
- **Tools**: which optional tools from the blueprint's `tools/README.md` the project needs (browser checks, live docs, containers), and any project-specific ones.
- **Base**: the skeleton every feature builds on: folder layout, app shell, shared types, test setup, a first page or endpoint that runs.
- **Seams for parallel work**: the module boundaries that let features proceed side by side, and the shared files that need an owner.

## 2. Write the context

- `PROJECT.md` at the root: scope, stack, how to run the app, the module map. Keep it under one page; it is read by every agent on every ticket.
- `GLOSSARY.md` and `docs/adr/`: written as the grilling resolves terms and decisions.
- A pointer to `PROJECT.md` in `AGENTS.md`.

## 3. Build the base

On a branch `feature/bootstrap`:

1. Scaffold the base with the stack's own generator where one exists.
2. Make `./check` real: lint, types, formatting and tests for this stack, plus the secret scan already in it. Done when `./check` is green on the base and red when you break a test on purpose.
3. Make `./setup` install everything a fresh worktree needs.
4. Add one test at each agreed seam, so workers see where tests go.

## 4. Hand over

Push `feature/bootstrap` and open a PR into `main`. If the remote has no `main` yet, ask the human to push the initial commit first. Tell the human the base is ready to check and merge; once it is merged, each feature starts with `factory-plan`.
