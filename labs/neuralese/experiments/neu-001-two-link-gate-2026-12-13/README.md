# NEU-001 pilot: frozen two-link gate and conditional latent probes

This is a local CPU pilot in the Neuralese series, not a reproduction of [LatentMAS](https://proceedings.mlr.press/v306/zou26k.html). The [frozen plan](PLAN.md) sets the stop/go criteria. The fixture uses a deterministic seed and 16 paired counterfactuals. The pair changes which badge a beacon points to, not the question, answer choices, or badge-color facts. A deterministic two-lookup parser independently checks all 32 gold answers from the presented tables and is never used during model inference. No evidence gives a balanced chance baseline of 16/32. The answer is the higher logit of two explicitly offered one-token colors.

CPU measurements on a single AMD EPYC cloud host, two threads, FP32, warm model weights. The reported times are median per case in a randomized arm order where applicable; model startup, real network transport and disk persistence are not counted. Same checkpoint within every latent comparison, no trained cross-model alignment. Model revision and runtime versions are in [measurements.json](measurements.json). Synthetic data only and no public per-case rationale strings or activation tensors.

## Results

| Phase | Arm | Correct out of 32 | Median wall time per case |
| --- | --- | ---: | ---: |
| gate | table | 16 | 981 ms |
| gate | prose | 16 | 910 ms |
| gate | empty | 16 | 800 ms |

The compact text arm did not meet the prespecified quality gate; no latent stages were run for that checkpoint.

Paired counterfactual choice changes (16 pairs): table **0**, prose **0**, no evidence **0**. The choice should change whenever the pointer selects the other colored badge.

## Reproduce

Use the previously pinned stack and verified Qwen weights from the [handoff-cost experiment](../neu-000-handoff-cost-2026-12-13/). For the 0.5B model run:

```bash
bash run-local.sh /absolute/path/to/venv/bin/python /absolute/path/to/qwen   7ae557604adf67be50417f59c2c2f167def9a775 /absolute/path/to/output
```

For export, run `publish_measurements.py` from a directory containing verified stage JSON outputs. Only the aggregate export is intended for publication.

## Prespecified Qwen3-0.6B fallback

Same fixture hash and scoring, native chat with thinking disabled. Text gate: table **21/32**, prose **22/32**, no evidence **16/32**. Table choices changed in **5/16** counterfactual pairs.

The baseline did not reach 26/32, so no fallback latent or transfer stage ran. The prespecified model screen stops here; changing the model/prompt again would require a new fixture for a generalization claim.

[Fallback aggregates](qwen3-measurements.json). Reproduce after running the primary gate with output directory `.`, then run `bash fallback-local.sh /absolute/path/to/venv/bin/python`.

## Exploratory two-call structured-text control (Qwen2.5-0.5B)

One call chooses a badge from only the beacon-to-badge table. A second call gets only that **model-chosen** badge and the color table. The joint answer was **16/32**, with **0/16** changed answers after the counterfactual. Step 1 alone: 14/32; step 2 **given the gold badge**: 18/32 (oracle diagnostic, not an end-to-end score). The two-call wall time is descriptive, not a tuned service benchmark. [Protocol](DECOMPOSITION.md) and [aggregate results](decomposition.json).

```bash
HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2   /absolute/path/to/venv/bin/python -B decompose.py --model /absolute/path/to/qwen --out decomposition.json
```

## Decision

Qwen3 showed some evidence sensitivity but did not meet the gate. The explicit two-call baseline did not rescue Qwen2.5; even its oracle second-hop diagnostic missed 14 cases. Prefer a fresh held-out fixture with a text model and answer format independently validated to pass, then compare a short observable intermediate message against latent steps. The present results diagnose these checkpoint/prompt/readout combinations, not whether either checkpoint could succeed with longer generation or a different prompt. Do not claim an end-to-end latent speedup from this round.
