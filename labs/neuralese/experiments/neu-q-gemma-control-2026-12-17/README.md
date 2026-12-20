# Gemma E4B · Visible IDs with a similar-source control

[Prospective manifest](MANIFEST.md) · [Code](bench.py) · [Scores without raw responses](results.json) · [Українською](README.uk.md)

**Stage Q, small dev calibration.** Gemma 4 E4B IT, Google's official QAT Q4_0, llama.cpp b13171, cloud CPU. Two task groups (D1 row-size and bound-parameter limits), 8 variants × 2 formats. Both modes have the same documents, prompt and fields; only the explicit enumeration of visible IDs differs. The two YES/NO controls have identical titles and opposite gold answers; a deterministic title-only method cannot exceed 2/4 correct decisions on the complete cases.

| Metric | ID pattern | Visible-ID enumeration |
| --- | ---: | ---: |
| Valid completion | 8/8 | 8/8 |
| Correct decision on complete cases | 3/4 | 3/4 |
| Correct decision and both pieces of evidence | 3/4 | 3/4 |
| Correct abstention with the required fields | 1/4 | 1/4 |
| Missing / conflicting record | 1/2 / 0/2 | 1/2 / 0/2 |
| False abstention on complete cases | 0/4 | 0/4 |

Paired: 0 wins and 0 losses for correctness, joint score and abstention. This is equality of per-case scores, not a claim that raw responses were identical. In the 2.2-million-byte row case, the model chose both correct sources but gave the wrong decision. It failed to abstain on both conflicts. Completions used 33–37 tokens; peak RSS was 7.33 GiB and requests took 5.1–6.9 seconds on this CPU. This is not a method speed benchmark.

**Run deviation.** The first process lost its GGUF when an unfinished initial download attempt reopened the same file: the file shrank and the process ended with SIGBUS after two responses. That attempt was not included in scoring. The file was recovered separately and SHA-256 verified; the entire frozen order was rerun unchanged. Scores and token counts for the two completed calls matched on rerun.

**Decision:** Gemma can run short cloud text tests but failed the small calibration's abstention threshold (1/4 instead of ≥3/4). Visible IDs showed no benefit on these harder cases. The earlier Qwen run used a different sample, so model family is not established as the cause. A useful follow-up would separate evidence selection, numeric comparison and conflict detection on the same data rather than adding another JSON schema. Q did not qualify; holdout/L/S/R were not opened. No OMEN or paid APIs were used.
