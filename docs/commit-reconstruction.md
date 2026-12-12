# Reconstructing ExLlamaV3 one commit at a time

Design proposal · 2026-12-12 · No generation or training run is implied by this document.

## Objective

Teach an open-weight developer model to build ExLlamaV3 in historical order, starting from an empty tree. For each change, reconstruct a plausible request a developer could have received, give the student access to the resources available at that point, and capture how it investigates, implements and verifies the change. Keep one primary curriculum of engineering tasks. Debugging, model support, maintenance and optimization arise naturally from the history.

A stronger **closed-weight frontier model** writes the assignments. The **open-weight model being trained** attempts them in fresh sessions. Git supplies the historical reference implementation. Only student-generated assistant tokens in verified successful trajectories receive supervised loss. The original patch, teacher prose and tool results never become assistant targets.

Train in chronological order only. Generate independent assignments in parallel, then restore walk order before training. Compare the tuned student with its base checkpoint on later changes under identical repository access. This measures the benefit of the complete curriculum. It cannot isolate the effect of ordering alone.

## 1. Establish the historical record

1. Verify the December 12 backup before extraction. Stream the five numbered parts in order (aa through ae) through SHA-256 and compare with the supplied whole-archive checksum. Exclude temporary upload files. Investigate any mismatch before extraction. Validate the separate packet-manifest archives against their sidecars.
2. Reconcile packet manifests, walk positions, upstream SHAs, parent SHAs, artifact hashes, review decisions and replacement attempts. Preserve rejected and superseded attempts in the audit record. Select at most one current evidence set per position. The observed manifest endpoint of 1,170 is an inventory clue, not a count of usable examples.
3. Pin the mined history and record its parent-before-child order. For a normal commit, export its first-parent tree and separately retain the target diff and resulting tree for the author and verifier. For merges, identify unique integration work and avoid teaching a previously landed change twice. Record no-op merges, metadata-only changes and exclusions in a coverage ledger.
4. Separate mechanical source evidence, licensed external resources, teacher-authored material and retrospective findings. Apply the [ancestor approval policy](ancestor-approval-policy.md) and [attribution rules](../ATTRIBUTION.md). Ancestor approval alone grants no training or publication approval. Leave walk records untouched. Build a separate export manifest that states which fields can be sent to a provider, included as context, used as targets and redistributed.
5. Reserve chronological training, development and locked evaluation ranges **before** generating examples. Group reverts, retries, backports and closely related patches. Check normalized diff and task similarity across splits. Exclude overlapping families from training or scoring and record the decision. Preserve authentic historical parent trees.

### Split by walk position

| Positions | Use | What the student sees |
|---|---|---|
| 1–950 | Training | Verified trajectories in historical order |
| 951–1,050 | Development | Unseen tasks for choosing the recipe and debugging evaluation |
| 1,051–1,170 | Locked evaluation | One final evaluation of the frozen recipe across the prescribed seeds |
| 1,171–2,264 | Prospective evaluation | Later tasks as the walk reaches them, scored before any future training on those positions |

These are position ranges. Exclusions stay visible as gaps. Keep every subtask, retry and derived example from a commit in its assigned split. Development and evaluation trajectories never enter this training run, even as hints or replay. Freeze the task author, evidence rules, prompt template, hint budget and checks across splits. Use permitted, reviewed Encyclopedia research for Stage A in all three initial ranges. Verify coverage first and defer missing entries rather than silently changing the evidence available to the author. The student gets only the assignment and permitted historical resources.

### Screen for known defects before authoring

Apply the [defect policy](defect-retrospectives.md) before generating traces. Use [eligible_revisions](../ledger/retrospectives.py) with a timezone-aware split cutoff and an explicit allowlist of evidence revisions for that split. It selects eligible records. A separate selection step must map those records to affected behavior and decide which tasks qualify. Record the policy version, cutoff, allowlist hash, eligible revision IDs, disposition and reason. Never use held-out discoveries to select training rows. Keep retrospective evidence private and separate from the historical author and student contexts.

- Exclude a target that introduces or modifies a confirmed defect by default. A verified fixing commit can supply a repair task at its own position if it passes the same checks. A partial target requires separate validation and a derived label.
- Hold relevant suspected or disputed findings for review. Check inherited defects for impact on this task. A refuted finding alone does not exclude a target.
- Keep the historical tree intact for replay even when a target is excluded. If a student avoids an upstream bug, accept an otherwise correct implementation on eligible tasks. In a continuous chain, test the actual precondition before a later repair. Score a demonstrated already-correct state separately from an applied repair. Log an inapplicable task if its premise has disappeared.

## 2. Build the curriculum from scratch

The root commit, `543c4b2`, adds 186 files and 61,017 lines. Git cannot tell us the order in which those files were originally written. Label the root sequence as a synthetic reconstruction.

- Build a dependency graph from imports, build requirements, symbols and Python-to-native bindings. Group cyclic dependencies and define observable interfaces between groups.
- Start from an empty directory. Derive small milestones with runnable checks wherever possible. Candidate milestones include package scaffolding, configuration, tensor loading, core layers, native operations, model assembly, generation and quantization. Let the graph determine the order.
- Materialize a reference snapshot after each milestone using only the designated subset of root content. Track temporary scaffolding explicitly and remove it by the final milestone. Verify that the assembled reference tree matches the root tree, including file modes. Review redistribution rights separately for early trees without a top-level license.
- For later commits, use one assignment per coherent change. Split large changes into ordered subtasks with explicit dependencies, intermediate snapshots and a final integration check. A single multi-turn trajectory can produce multiple training rows. Preserve its identity and supervise each assistant token once.

Mount the 30 entries excluded by the [root chapter manifest](../schema/root-chapters-v1.json) as checksummed fixtures at the milestones that need them, subject to redistribution rights. Never ask the student to generate the illustrations, calibration data or numeric tables.

The exact root-tree comparison checks the reference assembler only. Apply the defect policy to each derived milestone. Record the missing `exl3_gemv.cuh` include and setup source paths separately, with their actual evidence and review status. Use static checks for affected early stages. Start native build acceptance after the fixes at positions 6 and 9 have landed and the environment passes a build probe. Keep temporary scaffolding outside the reference tree and supervised patch. Never count a scaffolded build as proof that the historical tree compiled.

Keep the canonical timeline even when a student fails. Two modes answer different questions. **Historical replay** starts each task from the real parent and supports parallel generation. **Continuous reconstruction** starts each next task from the student's previous result and measures accumulated errors. Run short consecutive chains as a separate evaluation, recording every reset to a reference tree. Success on independent tasks alone does not demonstrate an end-to-end rebuild.

## 3. Stage A — A frontier model reconstructs the assignment

Use a closed-weight model with strong code reasoning. Give it the parent tree, commit message, target diff, relevant graph neighborhood and permitted historical evidence. Include reviewed annotations only where the export decision allows this use. Keep future commits, later defect discoveries and retrospective explanations out of the historical prompt.

Produce two separate records.

| Student-visible assignment | Private verification record |
|---|---|
| A plausible developer request and desired behavior | Target SHA, reference patch and evidence supporting each requirement |
| Constraints and observable acceptance criteria | Hidden checks, invariants and allowed implementation latitude |
| Pointers to useful tools, documentation, configs or modules | Reference symbols, exact edits and provenance |
| Optional graded hints | Subtask dependencies, expected scope and leakage checks |

State inferred motivation as a proposed task. Do not invent a reported failure, benchmark result or author intent. Prefer a precise requirement over a fictional bug report. Point to a subsystem or reference when helpful. Avoid giving away the edit, target commit identifier or a search string that uniquely supplies the answer.

Name the affected component and the boundaries that matter when several similar components could reasonably be changed. If the request leaves scope open, define acceptable alternatives before scoring. Specify public identifiers and interfaces that form part of the assignment's contract so later steps can call them. Derive those contracts from the current change and its ancestors without exposing future code.

Check prompts for copied solution hunks, future-only symbols, inaccessible pointers and underspecification. Have the author revise defective assignments before sampling students. Freeze the prompt, hint level and acceptance checks for each task version.

### Worked example — Ernie 4.5 MoE precision

In `6f9928b`, the Ernie 4.5 model builder selects FP32 for the routed experts' gate and up projection outputs. The activation still writes FP16 before the down projection. Dense-prefix blocks and shared experts retain FP16 intermediates.

> In Ernie 4.5, preserve single precision for the routed experts’ gate and up projection outputs until the activation consumes them. Trace how the model builder selects precision. Keep the activation output, down projection, routing, final output, dense-prefix blocks and shared experts unchanged. Follow the existing precision conventions and verify the scope of the change.

Give the student the parent tree and repository search. Privately check the routed projection outputs and the unchanged paths above. Distinguish inspection of the builder from execution of a forward pass. Neither establishes a measured numerical improvement without a comparison.

## 4. Stage B — The student solves the assignment

Start each attempt from the same pinned open-weight checkpoint in a fresh context. Gemma 4 26B-A4B-IT is the initial candidate. Record the exact revision, quantization, tokenizer, chat template, tool schema, generation settings and seed.

Define a separate `schema/student-tools-v1.json` and persistent student runner before generation. Leave the immutable [teacher tools](../schema/repo-tools-v1.json) and [teacher worker](../teacher/worker.py) unchanged. Workspace-relative reads, listing, search, diff, patch and execution must observe all previous edits in the same attempt. History tools may read the parent and its ancestors only. Test that a patch is visible to the next read and test command, that a fresh attempt starts clean, and that the target diff is unavailable. Use a separate isolated execution environment that supports the threads and subprocesses required by PyTorch and native builds.

1. Mount the parent snapshot in an isolated writable workspace. Hide Git objects containing the answer, target metadata, private checks and other workers' files. Restrict history tools to reachable ancestors of the parent. Use pinned historical resources for external lookups.
2. Supply the assignment and tool descriptions. Freeze tool names and argument schemas before the pilot. Use the same interface at inference. Start with repository listing, search, reads, bounded history, patch application and test execution. Add model config and tensor-header access where required.
3. Let the student inspect, edit, test and revise. Capture real calls, results, edits and concise observable explanations. Never fabricate tool responses. Record time, tokens, failures and the final workspace diff.
4. Sample independent attempts under fixed budgets. On failure, distinguish environment errors, ambiguous requests and genuine solution failures. Retry infrastructure errors separately. For difficult tasks, increase hint specificity or divide the task into smaller verified steps. Label assisted attempts and retain an unassisted baseline.
5. If all attempts fail, keep the gap visible. Do not splice the upstream patch or a frontier-generated solution into the student transcript. Queue the task for another attempt or a later checkpoint.

## 5. Verification and training export

Replay calls and edits against a clean snapshot with pinned dependencies. For executable changes, require a discriminating check that fails for the intended reason on the parent and passes on the reference before scoring the student. Reject checks that pass both, fail from missing infrastructure or fail on the reference. Use explicit structural checks for non-executable tasks. In a continuous chain also test the student's starting state. Check scope and behavior, allow equivalent implementations, and use fixed inputs, numerical tolerances and appropriate hardware for kernel changes. Require measured evidence for speed claims.

Assign a verification level such as static-only, executed CPU, executed GPU or benchmarked. Mark missing dependencies and unsupported hardware as blocked. Keep failed attempts for diagnosis. Start SFT with verified successes and report coverage by difficulty so easy changes cannot hide missing subsystems.

### Keep successful self-corrections

Label a verified solution `clean_success` when it requires no correction. Label it `self_corrected_success` when the student makes a mistake, observes evidence of it, revises its work and passes the same final checks. Preserve the genuine sequence, including the failed attempt and real diagnostic output. A failing test that demonstrates the original bug alone does not count as a student mistake. Label unresolved failures and infrastructure blocks separately and exclude both from SFT.

Keep one complete trajectory per row whenever it fits. Split only for context overflow or an explicit subtask reset, at a valid turn boundary with enough context to interpret the next action. Keep both success types in chronological order and report their counts, supervised tokens and performance separately. Start with equal per-token weighting. In a recovery trajectory the initial mistaken action also receives loss under this baseline. Track those spans so a later run can mask them while retaining the diagnostic context and correction.

Each example records the task and trajectory IDs, walk position, parent and target hashes, subtask order, split, hint level, generator revisions, evidence hashes, verification report, licenses and export permissions. Keep private metadata outside the model-visible conversation. Publish reproducible inputs only where licensed.

**Loss contract.** Apply loss to the student's own assistant tool calls, edits and final responses. Mask system messages, teacher-authored requests and hints, role headers as appropriate, tool results, padding and repeated context with the trainer's ignore index. Never render hidden references into the conversation. For split trajectories, mask earlier assistant turns already supervised in another row.

Test the actual Halo collator after chat templating, truncation and packing. Decode labeled spans and compare them with the intended student turns. Assert zero labeled teacher or tool-result tokens, no cross-example attention leakage, intact tool-call boundaries and at least one supervised token per row. Reject malformed rows. Masked prompts still condition the student's predictions.

## 6. Parallel execution and compute

Use a queue keyed by history revision, commit, subtask, prompt version, model revision and attempt seed. Cache immutable snapshots and validated assignments. Write artifacts atomically and resume by hash. Keep independent limits for API requests, input and output tokens, GPU memory, execution sandboxes and total spend.

- Frontier API workers can author unrelated commits concurrently. Start student generation as soon as each assignment passes validation.
- Keep inference and CUDA verification on separate devices or schedule them at different times. When hosted inference serves the student, reserve local GPUs for verification. When inference spans both 3090s, queue tests until the devices are free. Record device assignment and free memory for memory-sensitive checks.
- Independent historical snapshots remove most scheduling dependencies. Wait for prerequisite snapshots within the root and multi-step tasks. A continuous student-built chain must advance in order.
- Assemble accepted trajectories by walk position, subtask order and turn index. Preserve this order through the training sampler. Audit the actual batch order, including distributed sharding and sequence packing.

Reuse the [GPU worker cache design](gpu-test-worker.md). Key environments by Python version, requirements hash and resolved dependencies. Key extension builds by the actual edited source hash, build settings, PyTorch/CUDA versions and GPU architecture. Keep setup and test timeouts separate. Never reuse a binary after a relevant source or toolchain change.

Measure authoring tokens, student prefill and decode tokens, wall time, GPU-hours, acceptance rate and cost per verified task. Estimate total cost by change category using the pilot. Keep personal and competition-funded jobs in separate accounting records.

## 7. Pilot, training and evaluation

1. Select 25 training commits across early and later history, varied change sizes and subsystems. Run a separate root decomposition pilot. Start with one authored request and up to three independent student attempts per task. Inspect prompts, hints, tool replay and decoded loss masks by hand.
2. Establish base-model scores on a separate development set. Test a small Halo EXL3 QLoRA run and reload the adapter. Verify tool-call formatting and end-to-end scoring before scaling. Use the same checkpoint family for rollouts and training, recording any precision differences.
3. Train from the earliest eligible position forward. Keep sibling attempts together in deterministic order. Disable random sampling, length sorting and order-changing packing. Begin with unpacked examples and gradient accumulation toward a fixed supervised-token budget. Normalize loss by the total labeled tokens across the accumulation window and ranks. Use a short warmup followed by constant learning rate so late commits retain full learning rate. Record the warmup, learning rate, tokens per update, actual update count and position sequence. Before scaling, verify the observed order across workers and any distributed ranks.
4. Compare base and tuned models with identical tools, resource budgets and retrieval settings. Run both with and without supplemental retrieval. Measure verified task completion, regressions, attempts, tool calls, tokens, latency and longest successful continuous chain. Report assisted and unassisted scores separately. Use the locked set only after selecting the recipe.
5. Choose the recipe on development results, freeze it and run the locked evaluation once. Report coverage, negative results and resets. Keep prospective results separate. Expand generation only after checking verification reliability and cost on the pilot.

## 8. Provider terms and Halo publication

Review the agreement covering the actual account, endpoint, model and credit grant. Record the review date and decision for task generation, student conditioning, redistribution of prompts, training and public model release separately. Never upload the whole private backup to an inference endpoint.

Before paid work, confirm the active billing account, project, credit eligibility, expiration and spending cap. Track grant amounts and remaining balances outside the repository. A provider change does not change the provenance of existing annotations. If their use is unresolved, exclude them from all authoring inputs and apply a uniform mechanical-evidence recipe across splits or defer the affected run. Check the complete exported conversation for third-party excerpts, including masked tool outputs. Keep GPL-licensed QTIP reference excerpts out of the default public corpus and review any separately licensed material before release.

The [OpenAI consumer terms](https://openai.com/policies/terms-of-use/) and [Services Agreement](https://openai.com/policies/services-agreement/) address using outputs to develop competing models. The API agreement defines limited exceptions. The published provisions reviewed on December 12, 2026 do not state a blanket prohibition on task writing or an explicit exemption for masked prompts. Assess the intended specialized model and release under the applicable terms. If the intended use remains unresolved, obtain clarification or select a closed-weight provider that permits it. Apply the same analysis to previously generated material.

For a [Halo competition](https://whitecircle.com/halo/competition/terms) submission, use competition credits only for competition work and follow each partner's terms. Confirm that the entire submitted dataset, including visible prompts, can be published. Preserve upstream and third-party notices. Keep private review files, raw walk transcripts and credentials out of the release.

Use the competition branch's submission manifest to record all generating services and model versions, dataset and generation code, exact Halo recipe and command, seed, public checkpoint or adapter, evaluation data and a single reproducible evaluator for base and tuned models across three seeds. Check the current track requirements, writeup, public post and cutoff before submitting. If time is limited, reduce the number of tasks while preserving verification, split integrity and publication rights.
