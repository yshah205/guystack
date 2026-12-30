# Compact policy replay

Claude Sonnet, same two repair tasks as the original paired pilot. Fresh sessions in compact, baseline, full order after an isolation probe returned ABSENT. One batch per arm. All three passed four targeted checks. Compact and baseline proposed identical edits. Full added a body check to the Requests edit and also passed. The scorer counts Claude cache reads and creation as input.

| Policy | Words | Reported tokens |
|---|---:|---:|
| Baseline | 0 | 4732 |
| Compact | 111 | 4907 |
| Full | 299 | 5513 |

Compact used 606 fewer tokens than full (11.0%) and 175 more than baseline (3.7%). Measured overhead above baseline fell from 781 to 175 tokens. These short tasks did not exercise review, routing or memory. The compact candidate summarizes those behaviors and leaves detailed boundaries in the active policy and product spec. It is staged for evaluation and the installed policy is unchanged.

## Gemini replay

Gemini Helium Low ran standalone with the normal macOS login. The managed Guystack block was temporarily removed and restored byte for byte. A fresh baseline probe reported ABSENT. The standing spending rules remained in the normal Gemini instructions, so this run did not repeat them in the task prompt. The three conditions ran in baseline, full, compact order. All passed the four existing targeted checks. The Requests edits omit the upstream fix's empty POST header preservation. The selected checks did not exercise that behavior.

| Policy | Reported tokens | Targeted checks |
|---|---:|---:|
| Baseline | 18947 | 4/4 |
| Full | 19290 | 4/4 |
| Compact | 19201 | 4/4 |

The compact prompt used 89 fewer tokens than full (0.5%) and 254 more than baseline (1.3%). Counters come from the CLI's total_tokens field. One replay per condition. These figures do not measure subscription billing, T3 context injection or end-to-end workflow performance.
