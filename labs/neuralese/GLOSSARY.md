# Neuralese Lab working glossary

[Українською](GLOSSARY.uk.md)

**Neuralese** names a research area here, not a single mechanism or a proven universal language. Reports name the mechanism and state exactly what was compared.

| Term | Meaning | Evidence in mdlslab |
| --- | --- | --- |
| **Text exchange** | Sending words or structured fields (JSON). JSON changes the representation, not the channel into a latent one. | The text baseline (Q) tests decisions, evidence and abstention with insufficient data. Q dev v1 and v2 did not pass. |
| **KV-cache transfer** | Sending attention buffers already computed for a prefix to avoid reprocessing that context. | Controls show parity for compatible copies of one set of weights. This does not establish reasoning, cross-model compatibility, or end-to-end speed. Stage T. |
| **Latent step** | An extra internal computation step without a text token as an intermediate message. It can take place within one model, with no exchange. | Not measured in a confirmatory comparison. |
| **Latent exchange** | Transferring an internal representation from one role to another. L concerns the outputs of additional latent steps, not merely the cache of already known text. | L has not begun. Cross-model compatibility is a separate hypothesis. |
| **Emergent protocol** | Signals arise through training or interaction instead of being specified in advance. This describes their origin, not the format; emergent signals can be textual. | Not measured. An opaque signal alone is not evidence of deception or shared intent. |

## Report labels

**Q** text baseline quality · **T** transfer fidelity · **L** utility of latent steps across roles · **S** end-to-end speed at comparable quality · **R** independent reproduction. See the [protocol](EXPERIMENT-PROTOCOL.md).

- **Evidence:** A specific fact and the source fragment that supports it. The correct decision, both pieces of evidence, and response format are scored separately.
- **Source validity check:** Whether the record applies to the required environment, version or time. Where trusted metadata are available, this is a separate step, not a hint for the correct decision.
- **Abstention:** There is insufficient valid evidence or the valid evidence is irreconcilable. A refusal in a complete case counts separately as an error.
- **Observability:** What can be recorded and checked independently: participants, channel, source provenance, result and actions. A textual explanation is not a full record of internal computation.
- **Authorization:** A separate rule governing external actions. Neither text nor internal state grants permission.

[LatentMAS](https://proceedings.mlr.press/v306/zou26k.html) studied latent steps and shared memory in specified tasks; it does not show models acquiring goals of their own. [Brad Smith's article](https://blogs.microsoft.com/blog/2026/12/08/ai-safety-cant-wait/) raises oversight concerns. The lab distinguishes channel opacity, undesirable coordination and external authority. Current runs are offline, with no external tools or actions.

**Short report template:** stage → comparison → measurement → what this does not establish → next decision.
