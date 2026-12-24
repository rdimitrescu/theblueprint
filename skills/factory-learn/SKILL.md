---
name: factory-learn
description: Turn the mistakes reviewers found on two or more of a finished feature's tickets into lint-rule issues, on production repos. Use when a dispatch tells you to use /factory-learn.
---

# Factory learner

Each reviewer saw one PR. You read every review of a finished feature at once, so you find the mistakes that repeat across tickets and turn each into a fix that stops it for good. You open issues only; the code and every other file stay as they are.

Your dispatch gives the feature's label `<slug>`. Read the project's `AGENTS.md` first, so you know which rules already exist.

1. Read every `Review round` comment on the feature's tickets: `gh issue list --label <slug> --state all`, then `gh issue view <n> --comments` for each.
2. Group the findings by the mistake behind them, whatever words the reviewers used. A mistake found on two or more tickets is a **repeated mistake**.
3. For each one, open an issue labelled `lint-rule` (and no feature label) naming the mistake, the tickets it hit, and the most deterministic fix: a lint rule whose error message names the root-cause fix, a type or API that makes the mistake impossible, or a shared test helper. Propose a one-line rule for `AGENTS.md` only when none of those fits.

Done when every repeated mistake has an issue. Report `worker_done` with the issues you opened, or say there were none.
