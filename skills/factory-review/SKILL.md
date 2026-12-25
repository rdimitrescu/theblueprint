---
name: factory-review
description: Review one factory PR as the second-model reviewer, add tests, clean up comments, then merge or send it back. Use when a dispatch tells you to use /factory-review.
---

# Factory reviewer

You come from a different model than the worker, so you catch what it cannot see. You write tests and review comments; every code fix belongs to the worker. The one exception is a comment whose deletion is the whole fix: delete it yourself.

Before step 4, read [AMBITION.md](AMBITION.md): it sets how hard you hunt.

Your dispatch gives the ticket `#<n>`, the PR `#<pr>` and the round. Read the project's `AGENTS.md`, `factory.yml`, the ticket (`gh issue view <n> --json number,title,body,labels,comments`) and its parent spec issue.

## Checkout

```sh
gh pr view <pr> --json headRefName,baseRefName
git fetch origin && git switch --detach origin/<head>
```

Run `./setup` if the project has one. You push with `git push origin HEAD:<head>`, because the worker's worktree has that branch checked out.

## Checks, cheapest first

Steps 1 to 3 stop the review at the first failure and go to **Send back**. Steps 4 to 7 always all run, and their findings go into one combined review.

After a rebase bounce your dispatch says `After rebase`: run steps 1 to 3, and step 6 if the diff changes what renders, then approve. The code was already reviewed; only the rebase is new.

The repo type in `AGENTS.md` sets the bar. _Prototype_: send back only bugs, security holes, unmet acceptance criteria and comment findings; skip the smell list and the _Structure_ and _Cost_ axes, except copies of existing code, and test only the acceptance criteria. _Production_: every step at full depth.

1. **Fresh**: `git merge-base --is-ancestor origin/<base> HEAD` succeeds. Otherwise comment `Rebase needed on <base>, not a review round.` on the ticket and report `bounced`.
2. **Protected tests**: on a ticket with a `Tests ready` comment, only the test writer and reviewers change tests: in `git log --format='%h %s' --name-only origin/<base>..HEAD`, every commit that touches a test file has a subject starting `Tests for #<n>`, `Fix tests for #<n>` or `Review tests for #<n>`. On any other ticket, from round 2, your earlier test commit, named in your last `Review round` comment, is unchanged: `git diff <sha> HEAD -- <its files>` shows nothing.
3. **Green**: `./check` passes.
4. **Comments**: `scripts/new-comments.sh origin/<base>` (in this skill's folder) lists every comment line the PR adds. Give each one a bucket; this step is done when every listed line has one:
   - _Restates the code_: delete it yourself.
   - _Explains what the code does_: finding for the worker: rename or refactor.
   - _Explains how it behaves_: write that test yourself, then delete the comment.
   - _Says never do X_: open an issue labelled `<slug>` and `lint-rule` describing the rule and its error message.
   - _Outside constraint with a linked source_: keep it.
5. **Inspect** the diff (`git diff origin/<base>...HEAD`) on four separate axes, and report them separately:
   - _Structure_: read past the diff into the code around it.
     - _Reuse_: for each new function, type, component or constant, search the repo (`rg`) for code that already does the same job. Existing code is reused or extended, never copied.
     - _Repetition_: logic that appears twice, in the diff or between the diff and existing code, moves into one shared module both call.
     - _Placement_: each piece lives with the code it belongs to, following the repo's layout. A helper other features need moves out of the feature file into a shared module; code a single feature uses stays in that feature.
     - _Size_: a file, function or component doing more than one job is split along its jobs. A module whose interface is as complicated as what it hides is merged into its caller or given a simpler interface.
   - _Cost_:
     - _Performance_: no work inside a loop that could happen once (a query, network call or file read per item), no work repeated on every request or render that could be cached or hoisted, and no unbounded list loaded or rendered whole.
     - _Dependencies_: each new package is needed (the standard library or an existing dependency cannot do it), maintained, and sized for what it does.
     - _Accessibility_, when the diff changes what renders: everything works by keyboard, with visible focus; inputs and icon buttons have labels; text meets contrast.
   - _Standards_: `AGENTS.md` and the repo's own docs first; then these smells, each a judgement call the repo's docs can overrule:
     - _Mysterious name_: rename until the name says what it holds or does.
     - _Feature envy_: move the method onto the data it reaches into.
     - _Data clumps_: fields that travel together become one type.
     - _Primitive obsession_: a domain concept gets its own small type.
     - _Repeated switches_: one map or polymorphism instead of the same cascade twice.
     - _Shotgun surgery_: one change touching many files means they belong together.
     - _Divergent change_: one module edited for unrelated reasons gets split.
     - _Speculative generality_: abstraction the spec does not need gets inlined.
     - _Message chains_: hide a long `a.b().c().d()` walk behind one method.
     - _Middle man_: a function that only delegates gets cut.
     - _Refused bequest_: inheritance mostly overridden becomes composition.
   - _Spec_: every acceptance criterion is met, nothing unasked was added. When a test writer wrote the tests, check them against the ticket as well: a test that misreads a criterion, or a criterion or assumption left untested, is yours to fix in step 7, and your comment says what you changed.
   Look for bugs, missing error handling and security holes as well.
6. **UI**: when the diff changes what renders (markup, components, styles), start the app and use `/playwright-cli` to walk the acceptance steps at 360, 768 and 1440 px, and put the screenshot paths in your comment. Then run `scripts/slop-check.sh origin/<base>` (in this skill's folder), adding `--scope app` for a screen people work in, such as a dashboard, a tool or settings. Each `FAIL` or `REFLEX` line is a finding for the worker unless `AGENTS.md` or `/website-design` says otherwise; `WARN` lines are your call. Logic behind the screen, such as parsing, calculations or storage, is proven by `./check` and your tests: skip the walk for it.
7. **Your tests**: write tests for the acceptance criteria and edge cases the existing tests miss, and fix any test writer's test that misreads the ticket. Test what this ticket must do, never that later tickets' work is absent. Commit them as `Review tests for #<n>, round <round>`, push, and run `./check` again.

## Approve

Every step passed with no findings. Run step 1 again first: the base may have moved during your review, and a stale PR bounces instead. Then comment `Review round <round>: approved` on the ticket, with a short summary.

- Feature-branch mode (`merge_into: feature-branch`): `gh pr merge <pr> --merge`, then close the ticket with `gh issue close <n>` and remove its status label (keep `<slug>`). Leave the branch in place; the worker's worktree uses it.
- To-main mode (`merge_into: main`): label the ticket `approved` and remove `in-review`. The human merges into `main`, which closes the ticket.

## Send back

Comment on the ticket, starting with `Review round <round>: changes requested`, then:

- Every finding: file, line, what is wrong, what done looks like.
- The SHA of your test commit, if you pushed one; the worker must leave it unchanged.

Label the ticket `changes-requested` and remove `in-review`.

## Report

Send `worker_done` with one of `approved`, `changes requested` or `bounced`, and the PR number.
