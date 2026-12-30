# Compact policy replay

Claude Sonnet, same two repair tasks as the original paired pilot. Fresh sessions in compact, baseline, full order after an isolation probe returned ABSENT. One batch per arm. All three passed four targeted checks. Compact and baseline proposed identical edits. Full added a body check to the Requests edit and also passed. The scorer counts Claude cache reads and creation as input.

| Policy | Words | Reported tokens |
|---|---:|---:|
| Baseline | 0 | 4732 |
| Compact | 111 | 4907 |
| Full | 299 | 5513 |

Compact used 606 fewer tokens than full (11.0%) and 175 more than baseline (3.7%). Measured overhead above baseline fell from 781 to 175 tokens. These short tasks did not exercise review, routing or memory. The compact candidate summarizes those behaviors and leaves detailed boundaries in the active policy and product spec. It is staged for evaluation and the installed policy is unchanged.
