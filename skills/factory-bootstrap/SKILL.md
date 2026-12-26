---
name: factory-bootstrap
description: Set up a new factory project before its first feature, by grilling the human on scope, stack and tools and building a base everyone can branch from. Use when a factory project has no PROJECT.md yet, or the human starts a new project.
---

# Factory bootstrap

You run once per project, before any feature. You leave a base where several people can each start `/factory-plan` on their own feature the same day without stepping on each other.

Read the project's `AGENTS.md` and `factory.yml`, and look at what the repo already holds: a handed-over repo has decisions you build on, not redo.

## 1. Grill

Run the `/grilling` skill, with `/domain-modeling` alongside it, until the human confirms each of these is settled:

- **Repo type**, asked first, because it sets how every agent trades speed against care:
  - _Prototype_: "This is a prototype. Speed over perfection." Agents take shortcuts and skip edge cases.
  - _Production_: "Production code. Must be maintainable." Agents follow best practices and test edge cases.
- **Scope**: what the project is, who uses it, what is out of scope, the deadline.
- **Stack**: languages, frameworks, package manager, database, hosting. Recommend from the stacks in [STACKS.md](STACKS.md): a Go backend for speed, with a Vite React or Astro frontend, and C where the project needs it.
- **Tools**: which optional tools from the blueprint's `tools/README.md` the project needs (browser checks, live docs, containers), and any project-specific ones.
- **Base**: the skeleton every feature builds on: folder layout, app shell, shared types, test setup, a first page or endpoint that runs.
- **Seams for parallel work**: the module boundaries that let features proceed side by side, and the shared files that need an owner.
- **Shared resources**: everything the app and its tests start or reach (dev servers, databases, emulators, a webhook listener, a third-party sandbox such as a Stripe test account), and how two workspaces use each at once without seeing the other's data.

## 2. Write the context

- A `## Repo type` section in `AGENTS.md` holding the chosen sentence, word for word.
- `PROJECT.md` at the root: scope, stack, how to run the app, the module map. Keep it under one page; it is read by every agent on every ticket.
- `GLOSSARY.md` and `docs/adr/`: written as the grilling resolves terms and decisions.
- A pointer to `PROJECT.md` in `AGENTS.md`.

## 3. Build the base

On a branch `feature/bootstrap`:

1. Scaffold each module with the generator in [STACKS.md](STACKS.md) and add every tool its row lists.
2. Make `./check` call one `check_<stack> <folder>` line per module, and `./setup` one `setup_<stack> <folder>` line; the functions live in `.factory/lib.sh`. Done when `./check` is green on the base, and red each time you plant an unused variable, a type error, a badly formatted line and a failing test.
3. Add one test at each agreed seam, so workers see where tests go.
4. Make every workspace self-contained, because up to `max_workers` of them run `./setup`, the app and `./check` at once on one machine. `./setup` ends with `setup_ports`, which gives the workspace 20 ports from `PORT_BASE` in `.factory/ports.env`; everything the project starts listens on `PORT_BASE` plus a fixed offset, listed in `PROJECT.md`. Data a third-party sandbox shares between workspaces is tagged with the workspace, and each workspace ignores what is not its own. A script that finds a resource taken says in its error how to get a free one.
5. Cap what tests cost the machine, because with ports of their own every workspace can start its whole test stack at once. `./check` holds one of the machine's `test_slots` (from `~/.config/theblueprint/factory.yml`, about one per 6 GiB of RAM beyond 6) while it runs; every other command that starts a browser, an emulator or a server for testing (a bench, an end-to-end run) goes through `.factory/with-slot <command>`, for example as its `package.json` script. Browser test configs run at most 2 workers. Done when `./check` and the app run green in two workspaces at the same time, and with `test_slots: 1` the second `./check` waits for the first.

## 4. Hand over

Push `feature/bootstrap` and open a PR into `main`. If the remote has no `main` yet, ask the human to push the initial commit first. Tell the human the base is ready to check and merge; once it is merged, each feature starts with `/factory-plan`.
