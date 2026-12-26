---
name: factory-report
description: Report how a factory run went - where the time and tokens went per agent, bottlenecks, whether more agents would have helped, and what to change. Use when the human asks how a feature run went, or once a feature is finished.
---

# Factory run report

A script counts; you judge. Work from the collector's output only. Leave transcripts unopened and quote no message: they can hold pasted secrets, and reading them spends the tokens this report exists to save. The run may still be live; say which tickets are unfinished instead of counting them as slow.

## 1. Collect

From the planner's checkout, find the run with `orca orchestration run-current --json` (or `run-list`: the run whose tasks are this feature's `T#`, `W#` and `R#`), and read `max_workers` from `~/.config/theblueprint/factory.yml`. Then run:

```sh
python3 -I <this skill's folder>/scripts/collect.py --run <run id> --max-workers <max_workers>
```

It prints the summary tables and writes `facts.json` (its path is the last line) with per-agent tool breakdowns, label histories and minute-by-minute concurrency. Done when the summary has printed. A source it cannot read is reported as missing; carry on without it.

## 2. Answer every question

Each answer gives numbers, and each number traces to a table or a `facts.json` field. A figure from an unverified field says so. Where the data cannot answer, write "not measured" and name what would measure it.

1. **Time.** Wall time; minus the no-activity gaps (a gap that ends as the machine wakes from sleep is the laptop asleep); minus the minutes the planner waited on the human. What remains is factory time. Split it by phase, summed over tickets: tests, build, rework, review, hand-off gaps.
2. **Agents.** Every agent by wall time, with active and tool minutes, model calls and tokens. Flag wall far above active (waiting or downtime) and any agent over twice its role's median.
3. **Tokens and cache.** Claude totals per role: input, cache writes, cache reads, output, and cache hit rate. Name the drivers: peak context near the model's limit, compactions, cache writes far above the role's median (a cold restart or an idle gap past the 1-hour cache), and output-heavy agents. For Gemini, give model calls and the unverified peak context; its tokens are not recorded.
4. **Tools.** The top tools by total time. Every `wait for ...` row is contention or polling: name the shared resource (a port, a dev server, a test run) and the minutes it cost. Count `./check` runs per agent and spot repeats with nothing changed in between.
5. **Tests.** Lines of test against lines of code per ticket (`lines added` in the GitHub section); a ticket over 2 to 1 is over-tested unless its risk justifies it, so name it. Look for the same case tested at several layers and for setup copied between test files.
6. **Quality loop.** Review rounds, test writer reruns (disputes and changes), review gate results (passed, failed, stale), escalations, and the `Decided:` and `Changed:` counts, which are interruptions for the human. Say what each points to: unclear tickets, flaky tests, wrong tests, rework.
7. **More agents?** Peak agents against the cap, minutes at the cap, and minutes tickets waited for a free slot. Compare the critical path (blocked-by links, downtime removed) with factory time. If tickets never waited for a slot, more agents would not have helped; say whether dependencies, contention waits or hand-off gaps held the run back instead, and whether more agents would worsen contention.
8. **Limits and failures.** Usage-limit errors, telling Gemini quota apart from third-party model limits; agents killed or tasks never completed; fallbacks used.
9. **Bottlenecks.** The top three by minutes lost, each with its evidence, its cost in minutes and tokens, and one change that would remove it, named down to the file or setting (a blueprint skill, `factory.yml`, the project's `./setup` or test config).

Done when all nine have an answer.

## 3. Write it

Write `report.md` next to `facts.json`:

1. **Headline**: three lines. Factory time against wall time, the biggest bottleneck, and whether more agents would have helped.
2. **Where the time went**: the phase split and the gaps.
3. **Agents**: the table from step 2, sorted by wall time.
4. **Tokens and cache**.
5. **Bottlenecks**: the top three.
6. **What went wrong, per ticket**: one line each, unfinished tickets marked.
7. **Changes for the next run**: each mapped to a file or setting, marked where it needs the human's decision.
8. **Not measured**: the gaps in the data and what would close them.

Then show the human the headline and the three bottlenecks, with the report's path.
