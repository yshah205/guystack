# Paired validation • December 29, 2026

Decision: hold wider rollout. Retain the approved policy and measure a shorter candidate before replacing it. No permanent provider ranking is supported.

The same edits passed both task checks and both companion checks in every condition. We verified normalized response equality and executed the identical patch once per project. Original failing controls reproduced. The upstream Requests reference passed. This was a source-excerpt comparison, without repository navigation or independent agent review. The assistant selected excerpts and saw the tests. It is not a blind or official SWE-bench result.

| Model | Baseline tokens | Guided tokens | Change |
|---|---:|---:|---:|
| Codex GPT-6.3 Astra Low | 12983 | 13915 | +7.2% |
| Claude Sonnet | 4734 | 5423 | +14.6% |

Run `python3 benchmark/paired/summary.py` to recheck saved counters and edit hashes offline. Codex input includes cached tokens. Claude cache creation and reads are separate. These are reported whole-batch tokens, not subscription units or charges. Excludes diagnostic calls. One sample per arm cannot establish a general effect.

Codex ignored-user-config still loaded the policy in a probe. We discarded that setup, isolated CODEX_HOME and checked again. Claude used project-only settings. Both clean probes reported ABSENT. This is self-report, not an audit of hidden prompts. Identical spending instructions and task were provided, with POLICY.md added for guided arms. No private source, raw responses or credentials are stored here.

[Verified data](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) parquet SHA256 a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd. Requests base 22623bd8c265b78b161542663ee980738441c307. See PLAN.md for checks.

## Remaining gates

1. Validate Gemini isolation without changing HOME or touching Keychain. Keep Grok excluded. Verify T3 child context separately before claiming coverage.
2. Compare shorter instructions and unassisted sessions on unseen repository-level tasks with repeated trials, full edit access in disposable environments and held-out tests. Track retries, usage and false positives.
3. Only propose routing preferences after quality and token evidence supports them. Require approval before saving. Verify quota and fallback boundaries with simulations.
4. Validate independent reviews using real regressions, then retest total consumption including review overhead. Leave 1.0 gated on maintained quality and lower tokens per success.
