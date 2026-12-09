# Microsoft FreeHand — research proposal (2026-12-09)

Status: proposed, not validated. Priority: P1.

Sources: [upstream repository](https://github.com/microsoft/FreeHand), [configuration](https://github.com/microsoft/FreeHand/blob/main/docs/config.md), [upstream documentation](https://github.com/microsoft/FreeHand/tree/main/docs).

FreeHand explores a minimal model-facing harness: Bash, short descriptive prompt, model-managed context and runtime meters. Upstream claims better results for frontier models; independently reproduce rather than assume benchmark generalization. No built-in sandbox or approval prompt: run only in an isolated disposable environment with scoped credentials, no host secrets or production access. Pin upstream revision and record model/provider versions. Verify subscription authentication and terms, actual CLI flags and local endpoint compatibility before use.

## Local model experiment
Test FreeHand with OpenAI-compatible local inference on HP OMEN MAX 16 (RTX 5070 8 GB VRAM, 64 GB RAM), starting with Qwen3-Coder 30B quantized and a smaller coding model. Verify tool-call formatting, context management, shell reliability and memory/VRAM constraints. Compare same model and task under an existing compatible harness where available. Use disposable C# and Python repositories with seeded failures and deterministic tests. Record quantization, inference backend, context size, throughput, peak RAM/VRAM, task success, tool errors and repetitions. No assumption that minimal harness helps smaller models. Share results with Agent Pool; do not build a new harness.
