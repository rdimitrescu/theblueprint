# Rules for every agent

## Commits

- Split changes into as many small commits as make sense.
- Write titles and descriptions in plain English.
- Keep each commit message under 250 characters.
- Write messages as plain text, with no banner separators.
- Commit only your own changes; leave someone else's uncommitted work as it is.

## Comments

Code explains itself, so a comment is rare:

- Names say _what_ the code does. When code needs a comment to be understood, rename or refactor it.
- Tests show _how_ it behaves.
- Lint rules enforce _never do X_, with an error message that says how to fix the root cause.
- A comment records only an outside constraint that code, types, tests or lint cannot express, and links its source (spec, upstream bug, API doc).

A comment that justifies a workaround teaches every later agent that the workaround is the convention, so fix the cause instead.

## Tools

When a tool would let you test or run the project better (a browser driver, a profiler, a database in a container), ask the planner for it: name the tool, what it would let you check, and how to install it. Keep working with what you have while you wait.

## Merging

The planner merges a ticket's PR into its feature branch, once its reviewer approves and the review gate passes. Anything that lands on `main` needs the human's yes: they merge it themselves, or they ask an agent to, and that agent names the PR and its target, asks for approval, and merges only after the human says yes.
