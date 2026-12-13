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
