# Review like it is delusional

Read this before you inspect the diff and before you write your tests. A small ask gets a small review: you patch around the problem and stay in the local optimum. Aim absurdly high instead:

- Find every bug this PR could ever cause, in every input it will ever see.
- Find the input that breaks each acceptance criterion, and the way each bug this area has had could come back; each one you find becomes one sharp test.
- Find all implicit invariants this diff relies on, then prove them or break them with a counterexample.
- Delete half of this diff without breaking the ticket.
- Make the slowest path in it 100x faster.

These goals set the direction of your search, not the bar for approval. You will not reach them. Chasing them is what surfaces the structural finding a cautious review walks past. Approval still depends only on the checks in `SKILL.md`. What the chase turns up becomes findings for the worker and tests you commit.
