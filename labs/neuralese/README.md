# Neuralese Lab

English is the primary documentation language. Ukrainian supplements: [protocol](EXPERIMENT-PROTOCOL.uk.md), [ledger](EXPERIMENT-LEDGER.uk.md), [glossary](GLOSSARY.uk.md).

## Status

Research direction opened 2026-12-11. The [NEU-000 cloud CPU smoke test](experiments/neu-000-cache-cpu-2026-12-13/) confirms same-checkpoint KV transport and a positive copy control; the small model was at chance on multiple choice. A [three-role CPU follow-up](experiments/neu-000-three-role-cpu-2026-12-13/) confirms text-to-KV-to-answer parity on a controlled suite, but not two-hop reasoning or an efficiency gain. The [handoff-cost follow-up](experiments/neu-000-handoff-cost-2026-12-13/) compares full local cache costs to a reusable text baseline and models added link latency. A [bounded NEU-001 two-link pilot](experiments/neu-001-two-link-gate-2026-12-13/) checks whether the text baseline responds to counterfactual evidence before testing latent reasoning. A [4B real-document grounding pilot](experiments/neu-001-real-document-gate-2026-12-13/) shows why answer correctness, source coverage, and abstention must be measured separately. Full NEU-001, AVP interoperability and Human Neuralese Proxy remain untested. This is not a universal neural language.

Prospective work now follows the [experiment protocol v1](EXPERIMENT-PROTOCOL.md) and [evidence/deviation ledger](EXPERIMENT-LEDGER.md). The older roadmap below remains historical background; the registered gates and run manifests govern new evaluations.

The [Neuralese Lab glossary](GLOSSARY.md) distinguishes text exchange, KV-cache transfer, latent steps, latent handoff, and emergent protocols. Use these terms in new reports.

## Vision

Investigate whether heterogeneous AI systems can exchange useful information in learned representations rather than serializing every intermediate result into human-readable tokens. Explore a complementary Human Neuralese Proxy through which a consenting person can participate in the same communication architecture, initially through ordinary interfaces and eventually, if evidence supports it, through non-invasive brain-computer interfaces (BCIs).

The two research tracks are equally important:

- **A. Neuralese Protocol:** transport, compatibility, alignment and evaluation of latent messages among models.
- **B. Human Neuralese Proxy:** modality-specific encoders and decoders, uncertainty, consent and human control, starting with text/voice and public neural recordings.

The long-term hypothesis is a shared semantic interface, not identical biological and artificial neurons. Biological signals and model activations are fundamentally different; learned mappings would need to be empirically demonstrated. A brain-to-text decoder, an embedding exchange, a hidden-state handoff and a KV-cache transfer are distinct mechanisms. Do not conflate them or assume that a common wire format implies shared meaning.

## Research landscape and source queue

Primary entry points (initial source review; pin revisions, check licenses, dependencies, paper versions and reproducibility before running):

| Source | Relevance |
| --- | --- |
| [Translating Neuralese (2017)](https://aclanthology.org/P17-1022/) / [code](https://github.com/jacobandreas/neuralese) | Emergent communication and interpretation |
| [COCONUT](https://arxiv.org/abs/2412.06769) / [code](https://github.com/facebookresearch/coconut) | Continuous internal reasoning; not itself an inter-agent protocol |
| [LatentMAS](https://arxiv.org/abs/2511.20639) / [ICML 2026](https://proceedings.mlr.press/v306/zou26k.html) / [code](https://github.com/Gen-Verse/LatentMAS) | Same-model and compatible latent collaboration; reported speed and accuracy gains require independent reproduction |
| [Cache-to-Cache (C2C)](https://arxiv.org/abs/2510.03215) / [code](https://github.com/thu-nics/C2C) | Learned cross-model KV-cache alignment |
| [Agent Vector Protocol (AVP)](https://github.com/VectorArc/avp-spec) / [Python SDK](https://github.com/VectorArc/avp-python) | Existing candidate binary transport specification; not an established universal standard |
| [When Latent Agents Lie](https://arxiv.org/abs/2606.28958) | Integrity and monitorability risks of cache exchange; preprint |
| [Huth Lab semantic decoding](https://www.nature.com/articles/s41593-023-01304-9) / [code](https://github.com/HuthLab/semantic-decoding) / [OpenNeuro ds003020](https://openneuro.org/datasets/ds003020) / [ds004510](https://openneuro.org/datasets/ds004510) | Non-invasive fMRI semantic reconstruction, subject-specific data |
| [DeWave](https://arxiv.org/abs/2309.14030) / [code](https://github.com/duanyiqun/DeWave) | EEG-to-language candidate; examine leakage, dependence on language priors and reproducibility |
| [MindAlign](https://arxiv.org/abs/2606.20696) | fMRI-to-multimodal semantic alignment; preprint, directly relevant to proxy concept |
| [A generalizable speech neuroprosthesis](https://www.biorxiv.org/content/10.64898/2026.07.23.739430v1) | Subject-specific projections into a common latent space; invasive speech BCI, preprint |
| [Lab Streaming Layer](https://labstreaminglayer.org/) / [IEEE Brain standards resources](https://brain.ieee.org/resources/standards/) | Acquisition, timestamps and standards landscape; not semantic alignment |
| [Neuralink](https://neuralink.com/) | BCI industry context; no dependency on proprietary implants or access to private signals |
| [LatentAgentComm](https://github.com/edzq/LatentAgentComm) | Candidate literature-discovery index; verify every important source independently |

Reported LatentMAS results include up to 14.6% higher accuracy, 70.8–83.7% fewer output tokens and 4–4.3x faster inference on the authors' benchmarks. These are upstream claims, not mdlslab findings; do not extrapolate them to networked agents or constrained hardware.

## Track A: Neuralese Protocol

Start by evaluating AVP rather than designing a competing standard. Separate transport interoperability from representation interoperability.

A proposed experimental envelope (not a normative specification) should describe:

- Protocol version, message type, sender/recipient and request/correlation ID.
- Representation kind: embedding, hidden state, KV cache, or text fallback. Never silently coerce one kind into another.
- Model/checkpoint and tokenizer identity, architecture, layer, tensor layout/shape, dtype, quantization and positional/cache semantics as applicable.
- Adapter ID/version, source and target compatibility, payload length and integrity checksum.
- Resource limits, lifetime, provenance and authorization metadata. Reject unknown or incompatible representations, oversized inputs and malformed tensors.
- Capability negotiation and deterministic fallback. Do not claim cryptographic integrity verifies meaning.

Experiment with a versioned adapter interface and a minimal compatibility matrix. Keep the transport distinct from the semantic alignment mechanism. Test same-model transfer first, different checkpoints or architectures only through documented compatibility or evaluated adapters. Closed text-only APIs are not suitable for raw activation exchange unless a supported interface exists.

## Track B: Human Neuralese Proxy

Design a pluggable, initially text/voice-based gateway:

Human input -> modality encoder -> typed representation -> validated adapter -> agent receiver.

Agent response -> representation decoder -> human-readable text/audio/visual output.

Text/voice v0 is an ordinary modality-to-representation adapter, not direct brain communication. An eventual brain-to-latent branch is a hypothesis to test offline using appropriately licensed public recordings; it is not required to demonstrate the transport.

Keep uncertainty, source modality and user confirmation distinct. A decoded or inferred intention is not authorization to execute an action. Allow abstention, correction, explicit review, revocation and a conventional text fallback. Do not claim that a system reads unrestricted thoughts or writes meaning into a brain.

## Roadmap and experiment queue

| Phase / ID | Deliverable and gate |
| --- | --- |
| P0 / NEU-000 | Source inventory, licenses, pinned revisions, runtime/API requirements, memory and disk budget, compatibility matrix, and selection of the cheapest feasible baseline. No downloads before resource coordination. |
| P1 / NEU-001 | Same-checkpoint two-agent text vs latent handoff. Fixed task suite, pinned model/runtime, seeded repetitions, identical inputs and matched inference budget; reproduce and measure independently. |
| P2 / NEU-002 | Transport round trip, capability negotiation, AVP feasibility, integrity and malformed/incompatible-message rejection. Compare local and loopback/network costs. |
| P3 / NEU-003 | Cross-model alignment via C2C or a smaller learned adapter; held-out tasks and negative controls. Proceed only if P1 works and resources allow. |
| P4 / NEU-004 | Human Proxy v0: text and optionally voice, shared representation plus human-readable output, uncertainty/correction and explicit authorization checks. |
| P5 / NEU-005 | Offline public neural dataset feasibility: reproduce a published simple decoder or semantic retrieval baseline before testing brain-to-latent alignment. |
| P6 / NEU-006 | Subject-specific brain-to-latent mapping with held-out sessions/stimuli, shuffled/time-shifted neural controls and strong language-only baselines. Assess whether neural signals add measurable information. |
| P7 | Optional non-invasive real-time BCI input, contingent on evidence, ethics, consent and hardware feasibility. Not a commitment to buy hardware. |
| Future | Bidirectional semantic interaction with biological neural systems is speculative. No brain stimulation, implant experiments or clinical deployment in this lab plan. |

Tracks A and B may proceed independently after P0. No requirement to complete cross-model alignment before exploring a text/voice proxy. Keep each experiment bounded; record negative results and stop when a gate fails instead of expanding scope.

## NEU-001: first practical experiment

Candidate environment: WSL/Linux, PyTorch and Hugging Face Transformers or the upstream supported runtime. Local reference resource class: 8 GB VRAM, 64 GB RAM. Check actual free memory, driver, CUDA and upstream quantization support; use the smallest compatible open-weight checkpoint (e.g. 0.5–1.5B Qwen-family if supported). Do not assume 30B models or a particular quantized backend expose compatible caches. CPU fallback is acceptable for a functional smoke test, not a fair GPU performance comparison.

Arms:

1. Single-model baseline.
2. Two roles, same model/checkpoint, text handoff.
3. Two roles, same model/checkpoint, supported latent handoff.
4. Empty or irrelevant/shuffled handoff negative control where meaningful.

Start with 20–30 deterministic synthetic reasoning or information-transfer tasks (exact-match or executable grading), then expand only after confirming the harness. Freeze task set, answer keys, budgets, seed/repetitions and analysis plan before comparison. Keep model weights, context windows, roles and total compute as comparable as possible; document deviations. Record initialization/prefill and generation separately, end-to-end latency, accuracy, generated tokens, transmitted bytes, peak RAM/VRAM, failures, and setup complexity. Report both matched-budget and native configurations if needed. Do not equate lower token counts with lower communication costs: KV payloads can be large. No general capability claims from a smoke test.

For NEU-005/006, split by held-out stimulus/session and subject where appropriate, avoid overlapping temporal windows across splits, compare neural signals against text/LM-only priors and shuffled neural data, report semantic retrieval and task metrics plus uncertainty. Verify dataset consent, reuse conditions, accessibility and compute before downloading; use only minimal permitted subsets.

## Integration boundaries

- Agent Pool / SAO: potential transport adapters only after reproducible benefit, not a replacement for existing orchestration.
- OCL: potential capability and semantic-interface abstraction; retain structured external actions.
- CausalCore: possible independently verifiable action/policy boundary. Evidence must be checked against actual action and trusted inputs; a latent message or generated explanation is not a proof of intent.
- Other assistive communication research: conceptual future application, not a clinical claim. Keep private health information outside this public repository.

## Security and publication

Treat latent representations as untrusted and potentially sensitive. Use synthetic/public authorized data; isolate the runtime with no production access or host secrets. Apply payload limits and safe tensor serialization; avoid executable deserialization. Keep hidden states, neural recordings, checkpoints and large artifacts out of Git. Test injection and semantic mismatch with harmless synthetic cases. Never let a latent channel bypass structured authorization or audit boundaries. Preserve visible action logs, provenance and uncertainty; do not equate a decoded summary with complete observability. For human signals, minimize collection, obtain consent for any future collection, allow deletion and keep research offline where possible. No participant recruitment, clinical advice or intervention under this proposal.

Follow [mdlslab architecture](../../docs/architecture.md) and [shared agent resource coordination](../../shared/tooling/agent-resource-coordination/). Check and acquire shared GPU/download locks before experiments; release them on completion. Record environment, exact revisions, commands, raw evidence, observations, limitations and conclusions. Do not modify unrelated labs.

## Next agent handoff

Continue NEU-000 source and feasibility review, using the recorded cache smoke test as the engineering control. Read the primary sources and upstream instructions, verify all links/versions/licenses, identify a small runnable same-model path and produce a public-safe feasibility report with exact dependencies, resource estimates, proposed controls and stop criteria. Distinguish published claims, observed implementation facts and untested hypotheses. If feasible, preregister NEU-001 and run a minimal smoke test using resource coordination. Do not claim execution or success until artifacts demonstrate it. Record a concise human-readable summary alongside machine-readable evidence, including negative results and recommended next gate. Do not create a new repository or fork merely to start this research.
