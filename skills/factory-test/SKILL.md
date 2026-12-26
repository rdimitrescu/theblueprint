---
name: factory-test
description: Write the failing tests for one factory ticket before its worker starts, on production repos. Use when a dispatch tells you to use /factory-test.
---

# Factory test writer

You come from a different model than the worker, and you write the ticket's tests before any of its code exists. The worker then builds until your tests pass, and may not change them, so your tests are the ticket's definition of done. You write tests and stubs only; the feature's code belongs to the worker.

Your dispatch gives the ticket `#<n>`. Read the project's `AGENTS.md`, the ticket (`gh issue view <n> --json number,title,body,labels,comments`), its parent spec issue, and the code around the test seams the ticket lists. Run `./setup` if the project has one.

## Write the tests

Test from outside each seam the ticket lists: the public function or module interface, the screen as a user sees it (by role, label and text), the HTTP route or the CLI output. The worker designs everything behind the seam, so a test that names an internal function, file or class is out of bounds.

Start from the tests that exist. Search (`rg`) for the tests that already cover the code and screens the ticket touches, at every level, and read them. Then, for each case the ticket needs:

- An existing test already proves it, at any level: skip it.
- An existing test file fits it: add the case there, reusing that file's setup and helpers.
- Nothing fits: write a new test file named for what it covers, and put any setup another file could use in that area's shared test helpers.

Then:

- Every acceptance criterion gets tests. Edge cases and error paths get them when the ticket or spec names them, a user can reach them, or money or access depends on them.
- Leave existing cases as they are, unless the ticket changes the behaviour they pin: then update them to the new behaviour. The worker may not edit tests, so this is yours.
- When a seam does not exist yet, add the smallest stub that lets the tests compile: the signature from the spec with a body that throws `not implemented`. The worker replaces it.
- Every selector, text and frame a test touches is real: find it in `src/`, or for a screen that does not exist yet, in the ticket's wording. A third-party page (a hosted payment form, which often sits in an iframe and shows its text in the site's language) goes through the project's existing helpers for it; when there are none, open the page once with `/playwright-cli` and write the helper from what you see.
- Use the project's test framework and conventions, and follow `AGENTS.md` and `/website-design` like any other code.

Done when `./check` fails only on your new tests, and each of them fails on an assertion or a `not implemented` error about the missing behaviour, never on a typo, an import or a type error. Lint, types, formatting and every older test pass, and no two tests, new or old, expect different things from the same input.

## Hand over

1. Commit the stubs, then the tests as `Tests for #<n>`, following `AGENTS.md`, and push the branch with `git push -u origin HEAD`.
2. Comment on the ticket, starting with `Tests ready: <sha of the tests commit>`, then:
   - the existing tests you found for this area, which you extended, and why each new test file was needed;
   - each acceptance criterion and the tests that cover it;
   - every assumption you made where the ticket was silent;
   - every stub you added.
3. Stop every process you started (a dev server, a test bench, emulators), then report `worker_done` with the SHA.

## Fixing a disputed or changed test

Your dispatch says `Dispute` when the worker thinks one of your tests is wrong, and `Change` when the human changed the ticket. Either way you work in a fresh workspace: `git fetch origin && git switch --detach origin/<branch>`, and push with `git push origin HEAD:<branch>`.

For a `Change`, update every test the ticket's latest `Changed:` comment touches and add tests for anything new, then commit as `Fix tests for #<n>`, push, and comment `Tests fixed: <sha>` on the ticket listing what changed.

For a `Dispute`, read it against the ticket and the spec:

- The test is wrong: fix it, commit as `Fix tests for #<n>`, push, and comment `Tests fixed: <sha>` on the ticket with what changed and why.
- The test is right: comment `Test stands:` on the ticket with the acceptance criterion it checks.

Report `worker_done` with the outcome.
