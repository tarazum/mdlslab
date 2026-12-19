# Rattle lab — Can a model repair code without weakening its contract?

Proposed on 2026-12-20 · Exploratory protocol · No runs or measurements yet

The experiment separates three questions. Can a model implement a small function, can it supply a checkable proof, and would that proof still pass if the implementation were wrong? The last question tests the specification itself.

## RAT-000 · Establish a reference

Pin the [upstream revision](https://github.com/anthropics/rattle), its [agent instructions](https://github.com/anthropics/rattle/blob/main/skills/rattle/SKILL.md) and the compiler and AnTT builds. Record OS, kernel, CPU features, cores, RAM, disk, build flags, dependency versions, cold build time, peak memory and warm verification time. Record WSL2 and resource limits if applicable. Follow the [shared resource protocol](../../shared/tooling/agent-resource-coordination/) when applicable.

Start with a trusted upstream example. Rebuild a reviewed correct fixture and a deliberately wrong version twice from clean state. Require a completed proof check for the original and a specific failed obligation for the mutant. A diagnostic build, unresolved goals, a syntax error or a timeout cannot establish this pair. Stop and publish the blocker if the control fails.

The [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md) limits this preview to trusted inputs. Use only reviewed, self-contained exercises in a disposable offline environment with fixed build files, no secrets and no shared caches. Keep raw model output outside the build. Review and admit only safe, bounded edits before replay. Log rejected submissions separately. Never use a pass to authorize a deployment.

## RAT-001 · Compare generation with and without proof feedback

Freeze these synthetic tasks, reference evaluators, tests and mutants before generation. Inputs are unsigned 16-bit integers. Evaluate sums and products in widened arithmetic.

| Task | Contract | Held-out boundary | Wrong edit |
| --- | --- | --- | --- |
| Expiry | Refresh exactly when age exceeds limit | (10, 10) → false | Replace > with >= |
| Reserve | Accept exactly when cost + reserve ≤ cash | (cash 9, cost 8, reserve 2) → false | Ignore reserve |
| Quantity | Largest q with q × price ≤ budget for price > 0 | (budget 11, price 4) → 2 | Round up |

For each task prepare a weak contract as a negative control. For example, requiring only that quantity fits the budget admits a constant zero. The full contract must also establish that one more unit exceeds the budget. Demonstrate this distinction in RAT-000 before interpreting proof rates.

1. Select three available coding models and pin their actual versions, endpoints or local checkpoints, decoding settings, tool access and prompts. Record unavailable identities. Never silently substitute a model.
2. For each model and task run three fresh paired trials. Both arms receive the same contract and implementation stub with proof holes. Arm A gets compiler and public test feedback. Arm B also gets AnTT diagnostics. Both can edit the body and proof. Counterbalance order, clear context and withhold boundary tests and mutants.
3. Cap each arm at five submissions, 15 minutes and the same output-token allowance, fixed in the run manifest before starting. Exclude environment setup. The proposed matrix contains 54 sessions (3 models × 3 tasks × 3 pairs × 2 arms). Start with one pair on expiry. Expand only within available capacity. No paid calls are scheduled.
4. Evaluate both final submissions identically in a fresh environment. Reject changes to assumptions, specifications, tests, build settings or proof requirements. Report any added axiom or bypass. Replay the wrong edits under the same contract. For a surviving mutant, try to construct a proof for the wrong behavior and record a concrete counterexample. A stale proof failing after an edit alone does not show contract strength.

## Evidence and decision

Save a manifest, prompts, reviewed diffs, verifier logs and a CSV row per attempted arm under `labs/rattle/results/<run-id>/` after removing sensitive data. Record model, task, pair, arm, revisions, attempts, elapsed time, token usage, observed cost or unknown, test result, open goals, proof result, mutant result and exclusion reason. Keep a separate count of unstarted sessions.

Primary outcome per model is the number of paired wins, ties and losses for passing the independent tests **and** completing the proof under an unchanged full contract. Also report test-only passes, proof completion, admitted versus rejected submissions, median time to success, timeouts and total spend. Show denominators. Keep these pilot results descriptive.

Stop expansion if a wrong result satisfies the full contract or replay disagrees. Otherwise use the paired outcomes and time cost to choose a replication task. A proof covers only its stated assumptions. These small exercises cannot establish general model superiority or production readiness.
