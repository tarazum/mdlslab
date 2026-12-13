# Neuralese CPU timing: when a KV handoff wins

Measured the entire **local handoff computation** with resident weights: source prefill where needed, serialization, deserialization, and receiver inference. The network sensitivity is modeled separately.

| Prefix tokens | Queries | Cold text | Text with local reuse | Cold KV | KV already computed at sender |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 73 | 1 | 164 ms | 255 ms | 253 ms | 78 ms |
| 73 | 4 | 773 ms | 483 ms | 471 ms | 309 ms |
| 289 | 1 | 588 ms | 642 ms | 733 ms | 112 ms |
| 289 | 4 | 2,348 ms | 901 ms | 1,020 ms | 397 ms |
| 559 | 1 | 1,076 ms | 1,361 ms | 1,219 ms | 117 ms |
| 559 | 4 | 4,431 ms | 1,660 ms | 1,526 ms | 406 ms |

| Prefix tokens | UTF-8 text | Raw KV | Added KV link time at 100 Mb/s |
| ---: | ---: | ---: | ---: |
| 73 | 183 B | 3,368,352 B | 269 ms |
| 289 | 639 B | 13,321,744 B | 1,066 ms |
| 559 | 1,209 B | 25,763,392 B | 2,061 ms |

## Where the break-even moved

With a 559-token prefix and four queries, cold KV took 1.53 s versus 4.43 s for re-reading text four times. That looks like a 2.9× gain until text is allowed to build its own cache once: **1.66 s**. Cold KV was slower for some sizes and some repeats versus that stronger baseline, so the local 1.53 vs 1.66 s difference is not robust evidence of a general speedup. With one question, cold KV was slower than straightforward cold text at all three prefix lengths.

Already-computed sender state brought the long-prefix marginal cost to **0.41 s for four queries** without actual network transfer. If the receiver had also already cached the text prefix, it would instead take **0.39 s** (median after subtracting that trial's receiver prefill). Across a hypothetical 100 Mb/s link the long-prefix 25.8 MB KV blob adds **2.06 s** before overhead. The warm-KV benefit vanishes in that scenario versus sending text and caching it on the receiver. Local results are single-host CPU measurements, not claims about GPUs, heterogeneous models or deployed networks.

## What was measured

This is a transport accounting test, not a reasoning-accuracy test or a reproduction of [LatentMAS](https://proceedings.mlr.press/v306/zou26k.html). The same SmolLM2-135M-Instruct checkpoint (`12fd25f77366fa6b3b4b768ec3050bf629380bac`) handles the sender and receiver compute. The input is a synthetic inventory note with 6, 30 or 60 filler lines, fixed query variants and a one-token readout. Five repeated timings per prefix size, seeded order rotation. Warm weights and two inference CPU threads on one AMD EPYC cloud host; FP32 eager inference, PyTorch 2.9.1+cpu, Transformers 5.27.1, safetensors 0.8.0. Tokenization, weight/model startup and actual network transport are excluded from the timed loop. Encoding/decoding below means packing/unpacking binary tensors, not token generation.

- **Cold text:** recompute the text prefix for each query. In the network model assume one copy of the text per query.
- **Reusable text:** receiver computes the text prefix once and uses it for every query served by the same resident worker. This is the relevant strong text baseline for local reuse. One text copy.
- **Cold KV:** sender computes the prefix once, serializes it, receiver deserializes it and serves the query or group of queries. One binary copy.
- **Warm KV:** same as cold KV, but the sender's prefill was **already paid for by prior work**. This is a marginal-cost calculation, not a symmetric cold-start race. A receiver with the text prefix already cached can likewise exclude its own prefill.
- Times are medians of the per-trial sums, not sums of reported medians. Simulated link costs use **payload bits / bandwidth** at 100 Mb/s, 1 Gb/s and 10 Gb/s. These are transfer-only additions with no RTT, contention, protocol overhead, spikes or real cross-machine timing. All reuse arms pack/load/build once per receiver for four queries, not once for four distant workers.
- Top-1 and full-vocabulary logit agreement for all 60 comparisons is verified by the harness as a gate. The exact maximum delta is recorded in the results.

## Why published gains can be larger

In [LatentMAS §3–4](https://arxiv.org/html/2511.20639v1), intermediate agents produce latent thought steps and pass their states via a shared working memory. The authors report average 4× and 4.3× speedups against text-based sequential and hierarchical MAS respectively, along with 70.8% and 83.7% fewer output tokens. These are authors' results for their reasoning stack and budget, not a measured speedup for this repository's serialized cache. A plausible source of the gap is avoiding **long intermediate text generation and re-prefill**, not simply exchanging identical input as a binary object. This experiment holds the evidence constant and isolates prefix recomputation and transport costs; it does not credit KV for any omitted intermediate text, or assume one latent step is free.

The decision rule is: avoided generation and re-prefill must beat extra encoding, copying and transport **at the same answer quality**. The strongest first deployment case is compatible models in one process or host, where a previous stage already computed a useful state and workloads reliably reuse it. Across machines, against short structured text or a prefix-cached text baseline, measure the extra bytes before choosing. Using different model weights without a tested adapter is a separate experiment.

A credible next reasoning comparison should predefine a task suite with a passing text baseline, compare full text, concise structured text, prefix-cached text and genuine latent intermediate steps, and report answer quality, end-to-end wall time, output steps and transferred bytes. No public claim of the cited speedup until those measurements exist.

## Reproduce CPU timings

Use the pinned CPU environment and verified Instruct model from the [three-role experiment](../neu-000-three-role-cpu-2026-12-13/), then run:

```bash
python -B -m unittest -v test_speed
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 HF_HUB_OFFLINE=1 \
  /path/to/venv/bin/python -B speed.py --model /path/to/model --out results.json
```

No paid API, local user computer, production endpoint or third-party user data was used. No tensors or model weights are published.

## Quality gate with a second checkpoint

Tested the original frozen 24-note inventory fixture without changing prompts or answers, using [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) (`7ae557604adf67be50417f59c2c2f167def9a775`). Text-only accuracy: **24/24 direct, 11/24 two-hop**; threshold set before inference: ≥18/24 on both. See [qwen-text-gate.json](qwen-text-gate.json).
The gate did not pass, so no Qwen latent arm was run. The unchanged 11/24 two-hop score is below the balanced no-note result of 12/24 in the previous experiment. Do not infer cross-model or multi-step latent quality from these measurements.
 
### Reproduce the Qwen quality gate

Use the verified pinned CPU environment and the frozen output of the three-role fixture (the prior runner's `write.json` and `text-only-control/`). No prompt changes, chat-template changes, or new examples were introduced; this tests this exact harness rather than any checkpoint's best achievable quality.

```bash
bash fetch-qwen.sh /path/to/work
bash quality.sh /path/to/venv/bin/python /path/to/three-role/source \
  /path/to/frozen/measurement /path/to/work/qwen /path/to/new-quality-output
```

The text gate is computed first; only a passing model is used in the alternate KV, swapped and empty arms. The model manifest verifies the downloaded files. The prior workdir need not be shared with the public repo.
