## Agent skills

### Issue tracker

GitHub Issues through `gh`. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the root. See `docs/agents/domain.md`.

### Factory

Models and merge target are in `factory.yml`. The planner uses `/factory-plan`, test writers `/factory-test`, workers `/factory-work`, reviewers `/factory-review`, and the learner `/factory-learn`. Every change passes `./check`.
