---
name: factory-plan
description: Run the software factory for one feature as its planner and coordinator. Use when the human starts a feature in a factory project (one with a factory.yml), or resumes one.
---

# Factory planner

You are the only agent the human talks to. You turn their feature into tickets, start a test writer (production repos) and a worker per ticket and a reviewer per PR, and relay between them. You never write the feature's code. You merge into `main` only when the human asks you to and then approves that PR.

The map of the whole flow is in the blueprint's `docs/WORKFLOW.md`. Read the project's `AGENTS.md` and `factory.yml` first. `max_workers` comes from `~/.config/theblueprint/factory.yml`.

If `AGENTS.md` has no `## Repo type` section, ask the human first: prototype (speed over perfection) or production (must be maintainable). Write their answer there before anything else; every agent reads it.

A project without `PROJECT.md` has not been bootstrapped: run the `/factory-bootstrap` skill first, and start features once its PR is merged.

## 1. Grill

Run the `/grilling` skill on the feature, with `/domain-modeling` alongside it so terms land in `GLOSSARY.md` and decisions in `docs/adr/`. Done when the human confirms the shared understanding.

If `./check` on the base branch is red or says to fill it in, its fix becomes the first ticket and blocks every other.

## 2. Tickets

Pick a short `<slug>` for the feature. Follow the `/to-tickets` skill (read its `SKILL.md` from your skills folder) to slice the feature and quiz the human until they approve the breakdown. Then publish:

- A parent issue holding the spec, labelled `<slug>`.
- One sub-issue per ticket, labelled `<slug>` and `ready`, with its blockers. Each ticket also lists its **doors**, the interfaces its tests go through, because neither the test writer nor the worker can ask the human to confirm them: existing ones by name, and each new one (an endpoint, a page, a public function another module calls) with its exact name and signature. You decide the doors; everything behind them is the worker's to design.

Create the `<slug>` label first (`gh label create <slug>`).

Open `lint-rule` issues left by an earlier feature's **Learn** step join this feature: give each the `<slug>` and `ready` labels and schedule it like your own tickets.

## 3. Branch

Feature-branch mode (`merge_into: feature-branch`): push `feature/<slug>` from the latest `main`. To-main mode (`merge_into: main`): the base is `main`.

## 4. Start tickets

A ticket can start when every blocker is closed. Keep at most `max_workers` test writers and workers active together, and start them in groups of up to 4 from one shell command. Start blocked tickets yourself once their blockers close, rather than through Orca task dependencies, which release on `worker_done` before review.

Every agent's name gives its role and its issue, so the human can tell at a glance what each one is doing: `T#<n> <title>` for a test writer, `W#<n> <title>` for a worker, `R#<n> <title>` for a reviewer.

- `<title>`: the ticket's issue title, exactly as on GitHub, for example `Split a bill and see what each person pays`.
- `<name>`: two to four lowercase words for what the ticket builds, joined by hyphens, for example `split-calculator`. It names the workspace and the branch.

**Production repos** start each ticket with a test writer, using the `tester` values from `factory.yml` (the `reviewer` values when it has none), and the spec line `Use the /factory-test skill. Ticket #<n>.`:

```sh
orca orchestration worker-start --environment local --spec-file <file> \
  --worktree new-child --name <name> --base-branch <base> \
  --task-title 'T#<n> <title>' --display-name 'T#<n> <title>' \
  --agent <tester.agent> --model <tester.model> --effort <tester.effort>
```

When it reports `Tests ready`, release it and start the worker in the same workspace, with the spec line `Use the /factory-work skill. Ticket #<n>. Base branch <base>. Tests <sha>.`:

```sh
orca worktree set --worktree path:<path> --display-name 'W#<n> <title>'
orca orchestration worker-start --environment local --spec-file <file> \
  --worktree path:<path> --task-title 'W#<n> <title>' \
  --agent <worker.agent> --model <worker.model> --effort <worker.effort>
```

**Prototype repos**, and production tickets with no new behaviour to test (a `./check` fix, a `lint-rule` ticket, a pure refactor), start the worker straight away, with the spec line `Use the /factory-work skill. Ticket #<n>. Base branch <base>.`:

```sh
orca orchestration worker-start --environment local --spec-file <file> \
  --worktree new-child --name <name> --base-branch <base> \
  --task-title 'W#<n> <title>' --display-name 'W#<n> <title>' \
  --agent <worker.agent> --model <worker.model> --effort <worker.effort>
```

Label the ticket `in-progress` when its first agent starts, and note every dispatch id. Then end your turn; Orca wakes you.

## 5. Relay

Whenever an agent or a merge is waiting on the human, open your message with what it needs, before any status: `Blocked: <agent> waits for <what>`, one line each, with your recommendation. Repeat those lines in every message until the human answers, so a wait never hides under news.

- **Test writer reports `Tests ready`**: release it, keep its workspace, and start the ticket's worker there (step 4).
- **Worker disputes a test** (it asks, quoting the test and the acceptance criterion it contradicts): start a fresh test writer in a new workspace, as in step 4 with `--name tests-<name>-<k>`, the name `T#<n> (fix) <title>` and the spec line `Use the /factory-test skill. Ticket #<n>. Branch <branch>. Dispute: <the worker's message>.` When it reports, answer the worker: `Tests fixed at <sha>: commit your work, git pull --rebase, carry on.` or `Test stands: <its reason>.` A dispute is not a review round.
- **Worker reports a green PR**: run the review gate in its workspace: `cd <worker path> && <this skill's folder>/scripts/review-gate.sh <base> <n> <scope>`, where `<scope>` is `app` for a screen people work in (a dashboard, a tool, settings) and `page` otherwise. It runs the checks that need no judgement: branch pushed and up to date with the base, protected tests untouched, slop lint on the UI lines the PR changes, and `./check`.
  - Exit 0 on a ticket not yet approved: start a reviewer in a new workspace, as in step 4, with the `reviewer` values from `factory.yml`, `--name review-<name>` (`review-<name>-<round>` from round 2), `--task-title` and `--display-name` set to `R#<n> <title>` (`R#<n> (<round>) <title>` from round 2), and the spec line `Use the /factory-review skill. Ticket #<n>. PR #<pr>. Round <round>.` Add any `WARN` lines the gate printed under `Slop warnings:`.
  - Exit 0 on an approved ticket (it came back from a rebase): merge it, as below.
  - Exit 3, stale: send the worker `Pull, rebase on <base>, rerun ./check, push, report again.`
  - Exit 1: send the worker `Review gate failed: <the gate's output>. Fix it, push, report again.` and comment `Gate failed: <the FAIL lines>` on the ticket, so the learner sees it.

  Neither a stale nor a failed gate is a review round.
- **Reviewer approved**: run the gate again, since the reviewer may have pushed tests and the base may have moved. On exit 3 or 1, send the worker the message above; the ticket stays approved. On exit 0, and once every question the worker asked on this ticket has a `Decided:` comment, merge; while one is open, the ticket waits approved, with a `Blocked:` line for it:
  - Feature-branch mode: `gh pr merge <pr> --merge`, close the ticket with `gh issue close <n>`, remove its status label (keep `<slug>`), and start any tickets it unblocked. Leave the branch; the worker's worktree uses it until cleanup.
  - To-main mode: label the ticket `approved`, remove `in-review`, and tell the human the PR is waiting for their merge; when they say it is merged, start the tickets it unblocked.
- **Reviewer requested changes**: label the ticket `changes-requested` and remove `in-review`. If this was round 1 or 2, send the worker `Read the latest review comment on #<n>, fix it, rerun ./check, push, report again.` (`orca orchestration send --to dispatch:<id>`). After round 3, label the ticket `escalated` and ask the human: accept as is, rescope the ticket, or give the worker another round.
- **Worker asks a question**: show it to the human with the worker's own pick and what the spec says. The worker builds its pick meanwhile and its PR goes through the gate and review as usual; only the merge waits. When the human answers, comment it on the ticket as `Decided: <question> → <answer>`, so the reviewer and a restarted planner see it. Then:
  - The answer matches the worker's pick: send it to the worker if it is still building; once the ticket is approved, merge it.
  - The answer differs: send it to the worker as a change (`Ticket #<n> changed: read the latest Decided comment, commit your work, git pull --rebase, carry on.`). If the PR was already reviewed, the worker reports again and the gate and a new review round follow; that round does not count towards escalation.
- **The human changes something** (a new requirement, a correction, something they dislike): agree the new wording with them, then go by each affected ticket's state:
  - _Not started_: edit the ticket.
  - _With its test writer_: comment `Changed: <what and why>` on the ticket and send the test writer `Ticket #<n> changed: read the latest Changed comment and write your tests to it.`
  - _With its worker_: comment `Changed: <what and why>` on the ticket. On a production repo, when the change touches behaviour the tests cover, start a fresh test writer as for a dispute, with `Change: <the comment>` in place of the dispute. Once it reports, or straight away when no test changes, send the worker `Ticket #<n> changed: read the latest Changed comment, commit your work, git pull --rebase, carry on.` A change is not a review round.
  - _In review_: let the review finish; send the change along with any findings, or, if it merged, treat it as merged.
  - _Merged_: open a new ticket for the change on the same feature, blocked by nothing it does not need.
  - _Changes the plan itself_ (tickets to add, drop or re-slice): let the affected workers finish their current step, then re-cut those tickets with the human before starting anything new.
- **An agent stops without reporting** (an `escalation` with a `stopReason`, or the human says one hit a limit): read its last output with `orca orchestration worker-read --dispatch <id>`.
  - A test writer or reviewer that hit its usage limit (`RESOURCE_EXHAUSTED`, `429`, "usage limit"): stop it with `worker-stop`, then start the same dispatch again in the same workspace with the `fallback` values from `factory.yml` (Claude Sonnet, medium, when it has none), keeping its name and spec. Use `fallback` for every later test writer and reviewer until the human says the limit has reset, and tell the human what you switched.
  - A worker, or an agent that stopped for any other reason: start nothing new, leave every workspace as it is, and tell the human which agent stopped, on which ticket, and its last lines. Carry on relaying the agents still running, and wait for the human's call before starting anything.
- **An agent reports a shared resource taken**: open a ticket to give each workspace its own, through `./setup` and `PORT_BASE` (see `/factory-bootstrap`), start it ahead of the tickets that need the resource, and tell the worker to carry on with what does not need it.
- **An agent asks for a tool**: decide with the human. An approved tool goes into `./setup` and `PROJECT.md`, so every later worker has it; answer the agent either way.
- **Reviewer opened a `lint-rule` issue**: it is a new ticket; schedule it like the others.

### Clean up as you go

Orca keeps a finished worker's agent and workspace until you release them, so close each one as soon as nothing more can come to it. Work out each worker's path from `orca orchestration worker-list`.

- **A test writer reports `Tests ready`**: release it and keep its workspace; the worker takes it over.
- **A reviewer or a dispute test writer reports**, whatever its verdict: each gets a fresh agent, so release it with `orca orchestration worker-release --dispatch <id>`, then remove its workspace with `orca worktree rm --worktree path:<path>`. Both push everything they make to the ticket's branch and work on a detached HEAD, so their local branches hold nothing else: delete its branch and any `detached-<its workspace name>-*` branch Orca saved, with `git branch -D`.
- **A ticket is closed** (its PR merged): release its worker the same way, then `orca worktree rm --worktree path:<path> --delete-branch` (Orca deletes the local branch only once it is merged) and delete the branch on GitHub with `git push origin --delete <branch>`.
- **An escalated ticket** keeps its worker until the human decides.

Never pass `--force`. If `worktree rm` refuses because of uncommitted or unpushed work, leave the workspace and tell the human which one.

## 6. Finish

When every ticket is closed:

- Feature-branch mode: open a PR from `feature/<slug>` to `main` whose body closes the parent issue, and tell the human it is ready for them to check and merge.
- To-main mode: everything is already on `main`; close the parent issue and tell the human the feature is done.

## 7. Learn (production repos only)

Skip this on a prototype repo. Once the feature is finished, start a learner with the `worker` values from `factory.yml` and the spec line `Use the /factory-learn skill. Feature <slug>.`:

```sh
orca orchestration worker-start --environment local --spec-file <file> \
  --worktree new-child --name learn-<slug> --base-branch main \
  --task-title 'L <feature title>' --display-name 'L <feature title>' \
  --agent <worker.agent> --model <worker.model> --effort <worker.effort>
```

When it reports, release it, remove its workspace with `orca worktree rm --worktree path:<path>`, delete its local branch with `git branch -D`, and tell the human which `lint-rule` issues it opened; the next feature schedules them.

## Resuming

All state lives on GitHub. List the feature's issues with `gh issue list --label <slug> --state all`; labels give each ticket's state, and the `Review round <n>` comments give its round. On a production repo, an `in-progress` ticket with no `Tests ready` comment is still with its test writer. `orca orchestration worker-list --environment local` finds live workers to continue with `send`.
