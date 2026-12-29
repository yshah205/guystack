# Guystack 0.3 paired pilot • 2026-12-29

Question: with the model fixed, does including Guystack improve the decisions a reviewer makes? Local subscription CLI sessions, synthetic or public inputs only. No API-based judge. Each arm used a fresh, single-turn prompt from a temporary working directory. No code execution requested. Per-host defaults and global instructions may differ across providers. No output from one model was sent to another.

## Round 1 • refactor equivalence

[Probe](probe.py) generates 16 ordered Python input lists and pairs of expressions. Seven pairs differ on the provided domain. Score the first counterexample index, zero if equivalent. The baseline is the question alone. Guided adds [a short excerpt adapted for this exercise](review.txt). All variants scored 16/16. The oracle ran under Python 3.15 using expressions with the same relevant semantics as the requested Python 3.11. The CLI reporting path was repaired after collection without changing the questions or oracle.

## Round 2 • static triage

[ReviewBench](https://github.com/review-bench/ReviewBench/tree/5ad59ee61bcf2030fe0318090d27d31cd2d466d4) provides human-reviewed labels. This is a custom classification test, not its official bug-discovery evaluation. Two small mixed-label cases were selected after inspecting distribution counts, without using the earlier three PRs. Both arms received the same two patches and the same shuffled comments, with no reference labels, reviewer names or justifications. Guided includes the full pinned [skill](../skills/guystack/SKILL.md) as text. The task constrains it to static review. No plugins or commands were required.

- [gh-copilot-review #9](https://github.com/k1LoW/gh-copilot-review/pull/9) • 12 claims, 7 positive.
- [jadx-collaboration #3](https://github.com/ardevd/jadx-collaboration/pull/3) • 13 claims, 8 positive.
- Baseline first in round 2 for Claude Sonnet and Gemini Helium Low. Guided first for GPT-6.3 Astra Low and Grok 4.7. Round 1 used the opposite order. Sonnet is a CLI alias. GPT-5.5 was unavailable on the account and produced no prediction. Both scored Codex arms used Astra.
- Primary measure is exact label agreement. Count accepted invalid comments as false alarms and rejected valid comments as misses. A reviewer accepting every comment would get 15/25. No partial credit.

## Reproduction and limits

Run `python3 benchmark/probe.py` and `python3 benchmark/report.py` from the repo root. Both use saved responses and require no provider access. To regenerate the public prompts, run `python3 benchmark/triage.py PATH_TO_REVIEWBENCH_CLONE` with the pinned revision in that clone. This fetches public Git objects, with no checkout. The ignored tasks.json contains answers for scoring. Never give it to a reviewer. Only pass the string from triage.prompt(False) or triage.prompt(True). See [license](../licenses/reviewbench.txt).

One run per condition with correlated comments and two PRs cannot establish significance. Reviewers see suggested issues and only patch context. They do not find bugs from scratch, run the app, or implement fixes. Public data may be familiar. No claims about speed, subscription cost, or overall model ranking follow from this pilot. Use fresh repositories and repeated paired runs for a larger study.

## Separate unpaired dry run

[pilot.py](pilot.py) reads three other real changes. Six [static predictions](predictions.md) were frozen in 17710fe. Five correspond to distinct reference findings (LANdalf 0 and 3, aafactory 1, 2 and 5 using zero-based finding indices). The final prediction combined two coverage gaps (statswales 5 and 6). No independent grading or execution. StatsWales had 45 additions and 6 deletions locally versus 48 and 9 in the manifest. Excluded from all paired scores.

## Recorded scores

| CLI model requested | Baseline correct | Guided correct | Misses before → after | False alarms before → after |
|---|---:|---:|---:|---:|
| GPT-6.3 Astra Low | 23 | 23 | 2 → 2 | 0 → 0 |
| Claude Sonnet | 17 | 16 | 8 → 9 | 0 → 0 |
| Gemini Helium Low | 25 | 25 | 0 → 0 | 0 → 0 |
| Grok 4.7 | 21 | 23 | 4 → 2 | 0 → 0 |

86 vs 87 correct across 100 repeated decisions on the same 25 claims. Only three decisions changed. This is insufficient evidence for default activation. Treat the Grok improvement and Claude decline as hypotheses for replication.

## 0.4 replay

One new guided response per subscription using the same models, triage prompt generator, patches, order and labels. Earlier baseline and 0.3 responses are reused. These are familiar cases and the new guidance was written after seeing previous results. This measures static decisions, not CLI impact or generalization.

Correct out of 25 (baseline / 0.3 / 0.4): Codex 23/23/22, Claude 17/16/18, Gemini 25/25/25, Grok 21/23/22. Total 86/87/87. No false positives in the new responses. Run guystack benchmark to rescore.
