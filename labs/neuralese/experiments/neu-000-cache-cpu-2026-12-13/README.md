# NEU-000: Same-checkpoint cache handoff feasibility

**2026-12-13 UTC · Completed cloud CPU smoke test.** This is an engineering control before NEU-001, not a LatentMAS reproduction or a test of a universal language.

## Question

Can a separate receiver process continue a small open model from another process's serialized KV state without reading the handoff text? Does the receiver actually use the transferred content, rather than just accepting a well-formed cache? How large is the handoff?

## Source and feasibility check

| Path | What it establishes | Decision here |
| --- | --- | --- |
| [LatentMAS paper](https://proceedings.mlr.press/v306/zou26k.html) and [implementation](https://github.com/Gen-Verse/LatentMAS) | Uses latent collaboration; published code examples use substantially larger Qwen checkpoints. | Do not extrapolate upstream accuracy or speed, and do not run the full stack on this CPU pilot. |
| [Cache-to-Cache](https://arxiv.org/abs/2510.03215) | Cross-model alignment is a separate learned mapping problem. | No cross-model test or compatibility claim. |
| [AVP specification](https://github.com/VectorArc/avp-spec/blob/main/SPECIFICATION.md) | Candidate transport semantics and negotiation, separate from whether a receiver understands the representation. | Evaluate in NEU-002; this scratch envelope is not a wire standard or AVP interoperability test. |
| [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac) | Apache-2.0 small model with standard Llama-family cache. | Same checkpoint, same tokenizer, PyTorch CPU, FP32 inference, Transformers DynamicCache. |

The pinned weight file is approximately 269 MB (storage; not model runtime RAM). The run reused installed dependencies in an isolated cloud workspace, used two compute threads on a Debian 13 x86-64 AMD EPYC 9V74 class host, and never used a GPU, a paid API, private input or a shared local machine. Pin files and measured dependency versions accompany the code. No checkpoint, cache or full logit tensor is committed.

## Protocol

Sender writes a synthetic prefix as printable text for the baseline and separately prefills it into a safetensors KV artifact. A separate receiver runs each arm: recompute from text, use the correct cache and query, use the opposite fact's cache and the same query, or receive the query alone. The cache arm does not open the baseline text. Both arms process the same token sequence split into prefix and suffix. We check model revision, case ID, resource bounds, layer count, tensor layout and dtype before reconstructing the cache. This is a local file test, not encrypted transport or authorization. The models have no tools or external actions.

Two distinct 24-case fixtures: the fixed balanced box inventory multiple-choice fixture, then a deliberately simpler targeted copy diagnostic **after the first fixture reached chance**. Neither result is selected or pooled as a task benchmark. Each fixture pairs identical queries with opposite answers; that makes a receiver with no usable context score exactly 12/24 if deterministic. Numerical parity is measured over the full next-token vocabulary, separately from task scores.

## Results

| Fixture | Text | Correct KV | Swapped KV | No context | Text/KV choices match | Swaps changed choice | Max logit difference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Multiple choice | 12/24 | 12/24 | 12/24 | 12/24 | 24/24 | 0/24 | 0 |
| Copy diagnostic | 24/24 | 24/24 | 0/24 | 12/24 | 24/24 | 24/24 | 2.96e-05 |

| Fixture | Median UTF-8 handoff | Median serialized KV | Receiver text vs KV | Sender prefill + packet write |
| --- | ---: | ---: | ---: | ---: |
| Multiple choice | 95 B | 1,110,696 B | 154.1 vs 94.4 ms | 109.3 + 2.3 ms |
| Copy diagnostic | 24 B | 235,056 B | 84.1 vs 85.1 ms | 81.0 + 2.2 ms |

Timing is descriptive for this cloud host and excludes model load; receiver times do not include sender prefill, packet write or network transfer. A faster receiver on its own is not an end-to-end win. The KV payload preserves activations, not a cheap or auditable semantic message. Equal logits do not show that a model solved the task.

## Decision

Accept this as a **transport feasibility control**, not NEU-001 completion. Retain both fixtures, including the chance-level control. The next bounded comparison should first establish a capable text baseline on held-out tasks, then compare an actual agent-generated latent handoff against a text handoff at matched inference budget, with shuffled and empty controls. AVP support and cross-checkpoint mappings remain untested.

Human Neuralese Proxy is a separate question. A useful v0 is text in, validated representation, and human-readable output with a confidence/abstention or correction path. It does not require neural recordings or hardware. A decoded intent is not authorization. No biological recordings, medical claims or brain interfaces were involved.

## Reproduce

On Linux x86-64 with Python 3.12, Bash, curl and flock: `bash run.sh`. This fetches the pinned weights if missing, verifies SHA-256 hashes, runs unit tests and launches separate CPU processes. After model acquisition, inference runs offline. The handoff artifacts stay in ignored local scratch. The receiver consumes synthetic text only in the text baseline.

- [Multiple-choice measurements](../../results/neu-000-mcq-2026-12-13.json)
- [Copy diagnostic measurements](../../results/neu-000-copy-2026-12-13.json)
