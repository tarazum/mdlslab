# FileMem: evidence fidelity as a memory benchmark control

**Date:** 2026-12-29, 16:30 UTC. **Status:** research candidate, not an approved or executed experiment.
**Fit:** TAM-007 (baseline comparison), TAM-004 (correction), and future Continuity evaluations. No new lab or change to a frozen protocol.

## Primary evidence

[Nguyen et al., FileMem, arXiv:2612.42665v1, 26 December 2026](https://arxiv.org/abs/2612.42665), [full paper, Tables 2–4](https://arxiv.org/html/2612.42665v1), checked 2026-12-29. Author-reported, not reproduced here.

The proposed memory distinguishes whether a stored representation is suitable for a claim from whether it actually substantiates that claim. A file can be correctly retrieved while a summary is insufficient for a precise number, timestamp, or visual fact. The method inspects a more detailed source when necessary, subject to a budget.

| Table 2, same Qwen3.8-27B backbone | Answer accuracy | Unsupported claim rate | Supported claim recall |
|---|---:|---:|---:|
| Memory + semantic refinement | 55.8% | 11.7% | 69.6% |
| Full FileMem | 61.4% | 4.9% | 75.1% |
| Without escalation | 43.2% | 3.9% | 48.1% |

The last row is an important control: avoiding unsupported claims through silence alone is not success. Table 3 reports 26.7% less perception time from observation reuse for one 235-question sequence, corresponding to about 9% of end-to-end time; other profiles barely reused observations. Table 4 also reports greater total per-query time for FileMem than its memory baseline (3.4 vs 2.8 minutes). Neither result establishes a general speed gain.

## Existing lab fit

The TencentDB lab already plans fact retrieval, distractors, corrections, portability and simple-memory baselines. Continuity already separates memory behavior from the model. The proposed addition is **claim-specific evidence sufficiency** rather than another backend or a new retrieval metric. A repository and historical radar registry search did not surface FileMem by name; the existing TAM plans were checked directly. This is not proof that all related mechanisms are absent.

## Proposed bounded comparison, not launched

Build 24 fresh, fictional office-document tasks: eight answerable from a short summary, eight requiring an exact source region (table cell, date or image detail), and eight with missing or superseded decisive evidence. Use matched artifacts with immutable source identifiers and versions; include current and superseded versions. No actual personal files, chats, or workplace information.

Compare the same model and fixed task set, output schema and maximum inference/tool allowance:
- A: ranked summary retrieval only.
- B: ranked summary plus targeted source lookup governed by a predeclared claim-type and support rule. Reuse source observations only for compatible claims; stale observations must be ineligible.
- C: direct source retrieval baseline under the same maximum allowance, without the staged selection rule.

Include explicit unknown as a valid response. Score exact answer, exact source version/location, unsupported assertions (numerator and denominator), supported reference-claim recall, appropriate and false abstentions, source escalation count, total tokens and end-to-end time. Keep first-time and repeated inspections separate. Freeze the scoring key and order before running. For this small screening set, B must reduce unsupported assertions against A, recover at least two additional exact supported answers among the eight detail tasks, add no false abstentions in the eight summary tasks, and make no stale-evidence claim in the eight missing/superseded tasks. Compare B with C on both quality and actual resource cost; if unclear, report inconclusive rather than claim a win. Confirm on a new independent task set before broader conclusions. The screening gate is a proposed design, not a preregistered protocol.

**Next step:** review TAM-007 fixtures before deciding whether to add the matched control. Do not start a separate memory framework, install FileMem, use private media, invoke paid inference, or change the active lab schedule. No code or experiments performed for this note.
