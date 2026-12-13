# Three-role Neuralese smoke test (NEU-000 follow-up)

A model produces a synthetic text note, a second model turns it into internal attention state, and a third model answers from that state without receiving the note as text. This test asks whether the transfer preserves the text baseline's behavior, not whether the approach improves reasoning.

## Measured results

| Task | Text | Correct KV | Swapped KV | No note | Text–KV agreement | Choices changed by swapping KV |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct retrieval | 17/24 | 17/24 | 7/24 | 12/24 | 24/24 | 10/24 |
| Two-hop pointer | 11/24 | 11/24 | 13/24 | 12/24 | 24/24 | 6/24 |

Maximum absolute difference between the two answer logits in text and KV arms: 0. Median handoff: **84 bytes text** vs **4,451,576 bytes raw serialized KV**. See [results.json](results.json) for receiver-only timings and sender prefill plus serialization.

The binary handoff preserved the baseline's answers on both tasks in this tiny controlled suite. Direct retrieval changed when the evidence was swapped. Two-hop accuracy did not beat the no-note control, so identical text/KV behavior is not proof of useful multi-step reasoning. Raw KV is much larger than the original note here. Neither efficiency, cross-checkpoint latent compatibility, free-form generation quality nor a human interface was demonstrated. For a next reasoning test, first establish a text baseline that reliably solves a frozen held-out suite, then compare other channels; there is little to learn about reasoning improvements while the baseline is at chance.

## Protocol

The writer uses the [SmolLM2-135M base checkpoint](https://huggingface.co/HuggingFaceTB/SmolLM2-135M). It ranks two possible inline color continuations for a sentence. The harness places the winner and the other color into a fixed readable template, then creates a paired counterfactual that swaps the two colors but not the crate names or pointer. This is constrained text generation, not unrestricted prose. The sender and receiver run separate processes using the same [SmolLM2-135M-Instruct checkpoint](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct). That is three model roles and two distinct checkpoints; the two latent roles share weights.

There are 12 contrastive pairs (24 notes). For example, the writer's first note says that Ruby contains red, Jade contains blue, and the moon points to Ruby. The direct question asks for the color in a named crate; the two-hop question asks for the color in the crate the moon points to. Note order and pointer targets vary by pair. For each item the writer's paired notes have opposite answers, so ignoring the message gives exactly 50% with two allowed one-token colors. The receiver is scored by the higher of the two color-token logits, not by free-form generation. The scorer reads the answer key only after inference.

- **Text:** sender's evidence is supplied as its readable note; receiver tokenizes the note and a fixed prefix and prepends the result to the question tokens.
- **KV:** sender converts the fixed prefix plus that same note to FP32 attention keys and values. Receiver loads only the tensor packet and supplies question tokens. The original text files were moved out of the input path before this arm; the command accepts no text path and rejects unexpected files in its packet directory. The two processes ran on the same host; this is not an OS security boundary.
- **Swapped KV:** load the valid packet for the paired, contradictory note. **Empty:** no note or cache, only the question. These are negative controls against reporting an apparent success from fixed answer priors.
- The wire-byte comparison counts UTF-8 note bytes versus the full serialized packet. The fixed prefix is shared in the text arm, but is present in the raw KV cache because the cache contains the whole prefix. This is honest for this implementation, not an estimate for prefix sharing, quantized packets, or a networked transport.

## Reproduce

Tested on an AMD EPYC cloud CPU (two inference threads, FP32), Python 3.12.16, Torch 2.9.1+cpu, Transformers 5.27.1 and safetensors 0.8.0. No GPU, paid API, production integration, private data or human participant. No model weights, notes, activations or raw per-case rows are published; the fixture is generated from the script.

- To provision pinned CPU dependencies and fetch/check both public checkpoints: `bash run.sh /path/to/new-workdir`.
- With verified models and the pinned CPU environment already available: `bash run-local.sh /path/to/venv/bin/python /path/to/writer-model /path/to/bridge-model /path/to/new-output`.
- The local runner executes three unit tests, runs the writer, sender and all receiver arms as separate invocations, and writes `results.json`. Measured local receiver times include packet load and model forward but exclude tokenization, model startup and network. They are not end-to-end or matched-compute latency claims. Sender prefill plus serialization is separately available in the JSON.
