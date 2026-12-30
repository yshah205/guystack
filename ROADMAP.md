# Guystack release plan

Guystack helps T3 complete more verified development work within existing subscriptions. T3 remains the orchestrator. The active model coordinates with an always-on policy. The current pilot is v0.6 on Codex, Claude and Gemini. Grok stays out until re-enabled.

| Version | Deliverable | Exit gate |
|---|---|---|
| 0.7 | Compact policy and repeatable evaluation | Compare baseline, full and compact on unseen repository tasks. Include test coverage for preserved behavior such as empty POST headers. Promote the compact policy only if it preserves approved rules and shows a worthwhile reduction in total tokens per success. |
| 0.8 | T3 model preferences and quota pacing | Propose role assignments for approval. Verify provider and model-specific quota reads, stale data, reset timing, 80% warnings and 95% stops. Exercise checkpoint switches with native T3 handoffs. |
| 0.9 | Independent review and rollout verification | Verify fresh reviewer context and evidence-based resolution on substantial changes. Include review overhead in the comparison. Verify policy loading and rollback on each supported T3 provider, including delegated sessions. |
| 1.0 | Validated release | Confirm the quality and efficiency gates below in a fresh holdout and document measured results, limitations and rollback. |

## Evaluation

- Freeze task selection, checks, models, effort and thresholds before running. Use unseen externally authored repository issues and a separate set of approved tasks from your projects. Start with a small paired pilot, then repeat promising configurations on a fresh holdout.
- Run matched sessions in disposable checkouts. Keep reference fixes and withheld tests out of prompts. Verify baseline isolation, harness controls and actual user-facing behavior. Count unsuccessful runs, retries, handoffs and reviews.
- Report completion, regressions, total tokens per successful task and elapsed time. Compare within provider. Record cache accounting separately and mark unavailable measurements as unknown.
- Use subscription-only access and existing usage data. Keep all standing spend and quota limits. Leave the current pilot policy installed while evaluating candidates.

## Release decision

Proposed acceptance criteria to freeze before the holdout: lower total tokens per successful task, no decline in verified completion, zero introduced critical regressions and passing quota, activation and rollback checks. Report sample size and uncertainty. If the evidence is mixed, retain pilot status and revise the policy before retesting.
