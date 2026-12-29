# What counts as an improvement?

## Current evidence

Run `python3 -B -m unittest -v test_scope test_evidence`. Three temporary Git scenarios exercise a clean checkout, mixed local changes and an actual merge conflict. A separate test exercises committed content, paths, symlinks and bad inputs. The three new scenarios failed against 14c8bb8 because it printed no local status. They pass with the updated CLI. The prior skill already told the agent to check status separately. No review-quality or time savings follow from the CLI result.

## Paired review experiment (not yet run)

Question: does adding Guystack improve detection of real regressions at a similar quota cost?

1. Before any reviews, freeze a holdout set of at least ten historical pre-fix changes with runnable reproducers and ten matched clean controls from comparable projects. Exclude examples used to develop the skill. Keep fixes, future Git history and test answers hidden. Use local disposable checkouts and inspect dependencies before execution.
2. Run each change twice in fresh sessions with the same model, effort, tools, time limit, base and prompt. Randomize which arm runs first. The only difference is explicit Guystack activation in one arm. Keep global instructions identical. Never delegate without explicit authorization and verified subscription headroom.
3. Ask both arms to identify user-visible regressions and provide reproducible evidence. Strip labels and have a blinded evaluator replay each claim. Adjudicate valid unexpected findings separately. Missing proof is inconclusive. A clean control can still contain a real defect.
4. Record per case and arm: verified defects detected, missed known defects, false alarms, inconclusive findings, elapsed seconds and measured tokens if available. Record failed runs and quota stops. Never impute zero cost from a rounded usage display.
5. Report paired wins, losses and ties, false alarms per control, median time and quota cost. Include examples and uncertainty. Treat a small pilot as exploratory. Only recommend broader adoption if detection improves without an unacceptable increase in false alarms or usage. Agree on the tradeoff before running.
