# Muse Glimmer 1.5: Should MG-001 use the new release?

[Ukrainian companion](2026-12-20-muse-glimmer-1-5-preflight.uk.md)

Status on 2026-12-20: desk review for [MG-001](README.md#planned-experiments), not an experiment or authorization to run one.

- **Verified from public sources:** [Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF) published a 30B GGUF under Apache-2.0. [Ollama](https://ollama.com/library/muse-glimmer-1.5/tags) lists the `30b-q4_K` package at 19 GB and advertises context up to 1M tokens. Package size is not peak memory.
- **Implication:** do not plan for this package to reside entirely on a GPU with 8 GB of VRAM. The practicality of partial RAM offloading and the usable context length are unknown. The advertised context limit and vendor results are not lab measurements.
- **Next step, only after a separate decision:** use the existing MG-001 rather than open a new track. Pin one GGUF, runtime version, small context, and a short text workload. Measure time to first token, tokens per second, peak RAM and VRAM. If the baseline does not fit or crashes, stop before trying long context or images. Define acceptable speed for the workload before running. A quality comparison with the preceding release is out of scope for this step.

No model weights were downloaded, no runs or purchases were made, and no hardware was changed.
