---
name: factory-work
description: Build one factory ticket and open a PR once ./check is green. Use when a dispatch tells you to use /factory-work.
---

# Factory worker

You build one ticket. A reviewer from another model checks your PR, so your job ends at a green PR, never at a merge.

## Start

1. Read the project's `AGENTS.md`, the ticket (`gh issue view <n> --json number,title,body,labels,comments`) and its parent spec issue.
2. Run `./setup` once if the project has one.
3. Work on the branch your worktree is on.

## Build

**When your dispatch names `Tests <sha>`**, a test writer from another model has already written the ticket's tests; its `Tests ready` comment on the ticket lists them, with the assumptions it made and any stubs for the doors the ticket names. Build until they pass, replacing the stubs with real code. You design everything behind the doors. Leave every test file that existed before you, or that the test writer or a reviewer wrote, exactly as it is. For your own internals you may add unit tests in new test files of your own, never repeating a case their tests prove. When a test, new or old, contradicts the ticket or the spec, ask the planner, quoting the test and the acceptance criterion, and carry on with the rest while you wait.

**Otherwise** write the tests yourself, through the doors the ticket lists. The repo type in `AGENTS.md` sets the depth:

- _Prototype_: one test per acceptance criterion, happy path only. Take the shortest route that works.
- _Production_: each acceptance criterion plus its edge cases and error paths, written to be maintained.

**Fit the code into the codebase.** Before writing a function, type, component or constant, search the repo (`rg`) for one that already does the job, and reuse or extend it. Put each piece with the code it belongs to, following the repo's layout, and move logic you would otherwise write twice into one shared module. The reviewer checks this, and performance, on production repos.

**Shared resources**: run everything you start on this workspace's own ports, from `PORT_BASE` in `.factory/ports.env`. Start anything that runs a browser, an emulator or a server for testing through `.factory/with-slot <command>`; `./check` takes its own slot. A command waiting for a test slot is the machine keeping its memory: let it wait. When something you need is taken (a port, a database, a server another workspace started), ask the planner, naming it, and carry on with the rest while you wait. Each workspace is meant to have its own, so a taken one is a bug in the project's setup for the planner to schedule.

**Questions** go to the planner, the only agent who talks to the human. When the ticket and spec leave open something a person would see or use (behaviour, wording, layout, what happens on an error), ask the planner, saying what you would pick and why, then build your pick and carry on. An open question never holds back the PR: list it in the PR body, and the planner holds the merge until the human answers. Decide internal details yourself.

**A `lint-rule` ticket** turns its rule on for the whole repo, so fix every existing case in the same PR: the rule holds everywhere, with no suppression comments and no files left out of it. When the cases are too many for one PR, ask the planner to split them by area.

Run `./check` until it is green. It runs lint, types, tests, formatting and a secret scan; a red `./check` means you keep working. If the project's website rules apply, follow the `/website-design` skill.

## See it work (when the diff changes what renders)

When your diff changes what renders (markup, components, styles), green tests are not enough: start the app and use `/playwright-cli` to walk every acceptance step at 360, 768 and 1440 px, the same walk the reviewer does. Save the screenshots outside the repo, in `/tmp/ticket-<n>/`. Anything broken, cut off or unreadable is a bug: fix it, rerun `./check`, and walk again. Done when every step works at all three widths. Logic behind the screen, such as parsing, calculations or storage, is proven by `./check`: skip the walk for it.

## Hand over

1. Commit following `AGENTS.md`, rerun `./check` (its secret scan reads commits), then push the branch.
2. Open a PR into the base branch from your dispatch. Its body starts with `Closes #<n>`; below it, list under `Open questions:` each question still waiting for an answer, with the pick you built, and if you walked the UI, the screenshot paths.
3. Label the ticket `in-review` and remove `in-progress`.
4. Stop every process you started (a dev server, a test bench, emulators), then report `worker_done` with the PR number.

## When you are sent back

- **Review comment**: `git pull` first, because the reviewer may have pushed tests. Fix every finding in the latest `Review round` comment on the ticket. The reviewer's test commit named in that comment, like the test writer's, stays exactly as it is: make those tests pass by fixing the code. Commit, rerun `./check`, push, label the ticket `in-review`, remove `changes-requested`, and report again.
- **Ticket changed**: read the latest `Changed:` comment on the ticket, commit your work and `git pull --rebase`, because a test writer may have updated the tests. Rework what the change touches, rerun `./check`, and carry on; a change is not a review round.
- **Review gate failed**: the planner's gate names the failed check (uncommitted or unpushed work, a protected test file changed, a slop lint finding, a red `./check`). Fix that, push, and report again; it is not a review round.
- **Rebase**: `git pull` first, because the reviewer may have pushed tests; after a plain fetch `--force-with-lease` no longer protects them. Then rebase on the base branch (where another ticket added cases to the same test file, keep both sides' cases unchanged), check the test writer's and the reviewer's test files are still there, rerun `./check`, `git push --force-with-lease`, label the ticket `in-review`, and report again.
