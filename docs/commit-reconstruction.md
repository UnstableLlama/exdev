# Reconstructing ExLlamaV3 one commit at a time

Design proposal · 2026-12-12 · No generation or training run is implied by this document.

## Objective

Teach an open-weight developer model to build ExLlamaV3 in historical order, starting from an empty tree. For each change, reconstruct a plausible request a developer could have received, give the student access to the resources available at that point, and capture how it investigates, implements and verifies the change. Keep one primary curriculum of engineering tasks. Debugging, model support, maintenance and optimization arise naturally from the history.

A stronger **closed-weight frontier model** writes the assignments. The **open-weight model being trained** attempts them in fresh sessions. Git supplies the historical reference implementation. Only verified student-generated assistant tokens receive supervised loss. The original patch, teacher prose and tool results never become assistant targets.

The main experiment asks whether this curriculum improves performance on later, unseen engineering changes when the base and trained models receive identical repository access.

## 1. Establish the historical record

1. Verify the December 12 backup before extraction. Stream the five numbered parts in order (aa through ae) through SHA-256 and compare with the supplied whole-archive checksum. Exclude temporary upload files. Investigate any mismatch before extraction. Validate the separate packet-manifest archives against their sidecars.
2. Reconcile packet manifests, walk positions, upstream SHAs, parent SHAs, artifact hashes, review decisions and replacement attempts. Preserve rejected and superseded attempts in the audit record. Select at most one current evidence set per position. The observed manifest endpoint of 1,170 is an inventory clue, not a count of usable examples.
3. Pin the mined history and record its parent-before-child order. For a normal commit, export its first-parent tree and separately retain the target diff and resulting tree for the author and verifier. For merges, identify unique integration work and avoid teaching a previously landed change twice. Record no-op merges, metadata-only changes and exclusions in a coverage ledger.
4. Separate mechanical source evidence, licensed external resources, teacher-authored material and retrospective findings. Apply the [ancestor approval policy](ancestor-approval-policy.md) and [attribution rules](../ATTRIBUTION.md). Ancestor approval alone grants no training or publication approval. Leave walk records untouched. Build a separate export manifest that states which fields can be sent to a provider, included as context, used as targets and redistributed.
5. Reserve chronological training, development and locked evaluation ranges **before** generating examples. Group reverts, retries, backports and closely related patches. Check normalized diff and task similarity across splits. Exclude overlapping families from training or scoring and record the decision. Preserve authentic historical parent trees.

## 2. Build the curriculum from scratch

The root commit, `543c4b2`, adds 186 files and 61,017 lines. Git cannot tell us the order in which those files were originally written. Label the root sequence as a synthetic reconstruction.

- Build a dependency graph from imports, build requirements, symbols and Python-to-native bindings. Group cyclic dependencies and define observable interfaces between groups.
- Start from an empty directory. Derive small milestones with runnable checks wherever possible. Candidate milestones include package scaffolding, configuration, tensor loading, core layers, native operations, model assembly, generation and quantization. Let the graph determine the order.
- Materialize a reference snapshot after each milestone using only the designated subset of root content. Track temporary scaffolding explicitly and remove it by the final milestone. Verify that the assembled reference tree matches the root tree, including file modes. Review redistribution rights separately for early trees without a top-level license.
- For later commits, use one assignment per coherent change. Split large changes into ordered subtasks with explicit dependencies, intermediate snapshots and a final integration check. A single multi-turn trajectory can produce multiple training rows. Preserve its identity and supervise each assistant token once.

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

Check prompts for copied solution hunks, future-only symbols, inaccessible pointers and underspecification. Have the author revise defective assignments before sampling students. Freeze the prompt, hint level and acceptance checks for each task version.

### Worked example — Ernie 4.5 MoE precision

The reference for `6f9928b` changes the intermediate dtype from half to float while retaining the float output. A possible student request follows.

> Review the Ernie 4.5 mixture-of-experts configuration. We want full single precision for intermediate expert calculations while keeping the current output precision and routing behavior. Check how the shared MoE implementation handles the model's configuration, make the smallest appropriate change and verify it.

Give the student the parent tree, repository search and a way to run a focused check. Keep the diff private. Verify intermediate precision, output dtype and routing settings. Record whether the check inspected configuration or actually executed a forward pass. A configuration check alone cannot support a claim of measured numerical improvement.

## 4. Stage B — The student solves the assignment

Start each attempt from the same pinned open-weight checkpoint in a fresh context. Gemma 4 26B-A4B-IT is the initial candidate. Record the exact revision, quantization, tokenizer, chat template, tool schema, generation settings and seed.

1. Mount the parent snapshot in an isolated writable workspace. Hide Git objects containing the answer, target metadata, private checks and other workers' files. Restrict history tools to reachable ancestors of the parent. Use pinned historical resources for external lookups.
2. Supply the assignment and tool descriptions. Freeze tool names and argument schemas before the pilot. Use the same interface at inference. Start with repository listing, search, reads, bounded history, patch application and test execution. Add model config and tensor-header access where required.
3. Let the student inspect, edit, test and revise. Capture real calls, results, edits and concise observable explanations. Never fabricate tool responses. Record time, tokens, failures and the final workspace diff.
4. Sample independent attempts under fixed budgets. On failure, distinguish environment errors, ambiguous requests and genuine solution failures. Retry infrastructure errors separately. For difficult tasks, increase hint specificity or divide the task into smaller verified steps. Label assisted attempts and retain an unassisted baseline.
5. If all attempts fail, keep the gap visible. Do not splice the upstream patch or a frontier-generated solution into the student transcript. Queue the task for another attempt or a later checkpoint.

## 5. Verification and training export

Replay calls and edits against a clean snapshot with pinned dependencies. Check patch applicability, scope and relevant behavior. Where practical, demonstrate the acceptance check on the parent and historical solution before scoring a candidate. Compare behavior against the reference while allowing equivalent implementations. Use numerical tolerances, fixed inputs and appropriate hardware for kernel changes. Require measured evidence for speed claims.

Assign a verification level such as static-only, executed CPU, executed GPU or benchmarked. Mark missing dependencies and unsupported hardware as blocked. Keep failed attempts for diagnosis. Start SFT with verified successes and report coverage by difficulty so easy changes cannot hide missing subsystems.

Each example records the task and trajectory IDs, walk position, parent and target hashes, subtask order, split, hint level, generator revisions, evidence hashes, verification report, licenses and export permissions. Keep private metadata outside the model-visible conversation. Publish reproducible inputs only where licensed.

**Loss contract.** Apply loss to the student's own assistant tool calls, edits and final responses. Mask system messages, teacher-authored requests and hints, role headers as appropriate, tool results, padding and repeated context with the trainer's ignore index. Never render hidden references into the conversation. For split trajectories, mask earlier assistant turns already supervised in another row.

Test the actual Halo collator after chat templating, truncation and packing. Decode labeled spans and compare them with the intended student turns. Assert zero labeled teacher or tool-result tokens, no cross-example attention leakage, intact tool-call boundaries and at least one supervised token per row. Reject malformed rows. Masked prompts still condition the student's predictions.

## 6. Parallel execution and compute

Use a queue keyed by history revision, commit, subtask, prompt version, model revision and attempt seed. Cache immutable snapshots and validated assignments. Write artifacts atomically and resume by hash. Keep independent limits for API requests, input and output tokens, GPU memory, execution sandboxes and total spend.

- Frontier API workers can author unrelated commits concurrently. Start student generation as soon as each assignment passes validation.
- Run student rollouts locally on the dual 3090s or on hosted GPUs. Run CPU checks concurrently and queue GPU-dependent checks separately. Scale workers from measured throughput and provider limits.
- Independent historical snapshots remove most scheduling dependencies. Wait for prerequisite snapshots within the root and multi-step tasks. A continuous student-built chain must advance in order.
- Assemble accepted trajectories by walk position, subtask order and turn index. Preserve this order through the training sampler. Audit the actual batch order, including distributed sharding and sequence packing.

Measure authoring tokens, student prefill and decode tokens, wall time, GPU-hours, acceptance rate and cost per verified task. Estimate total cost by change category using the pilot. Keep personal and competition-funded jobs in separate accounting records.

## 7. Pilot, training and evaluation

1. Select 25 training commits across early and later history, varied change sizes and subsystems. Run a separate root decomposition pilot. Start with one authored request and up to three independent student attempts per task. Inspect prompts, hints, tool replay and decoded loss masks by hand.
2. Establish base-model scores on a separate development set. Test a small Halo EXL3 QLoRA run and reload the adapter. Verify tool-call formatting and end-to-end scoring before scaling. Use the same checkpoint family for rollouts and training, recording any precision differences.
3. Compare a chronological pass against a shuffled control with the same rows, supervised tokens, optimizer settings and seeds. Disable implicit shuffling for the chronological arm. Test windowed replay later if early skills regress. Keep later checkpoint-generated data in separately versioned rounds.
4. Compare base and tuned models with identical tools, resource budgets and retrieval settings. Run both with and without supplemental retrieval. Measure verified task completion, regressions, attempts, tool calls, tokens, latency and longest successful continuous chain. Report assisted and unassisted scores separately. Use the locked set only after selecting the recipe.
5. Scale if the pilot shows reliable verification, acceptable cost and improved development performance. Publish negative results and coverage gaps alongside successes. Keep the long-term walk independent of any competition deadline.

## 8. Provider terms and Halo publication

Review the agreement covering the actual account, endpoint, model and credit grant. Record the review date and decision for task generation, student conditioning, redistribution of prompts, training and public model release separately. Never upload the whole private backup to an inference endpoint.

The [OpenAI consumer terms](https://openai.com/policies/terms-of-use/) and [Services Agreement](https://openai.com/policies/services-agreement/) address using outputs to develop competing models. The API agreement defines limited exceptions. The published provisions reviewed on December 12, 2026 do not state a blanket prohibition on task writing or an explicit exemption for masked prompts. Assess the intended specialized model and release under the applicable terms. If the intended use remains unresolved, obtain clarification or select a closed-weight provider that permits it. Apply the same analysis to previously generated material.

For a [Halo competition](https://whitecircle.com/halo/competition/terms) submission, use competition credits only for competition work and follow each partner's terms. Confirm that the entire submitted dataset, including visible prompts, can be published. Preserve upstream and third-party notices. Keep private review files, raw walk transcripts and credentials out of the release.

Use the competition branch's submission manifest to record all generating services and model versions, dataset and generation code, exact Halo recipe and command, seed, public checkpoint or adapter, evaluation data and a single reproducible evaluator for base and tuned models across three seeds. Check the current track requirements, writeup, public post and cutoff before submitting. If time is limited, reduce the number of tasks while preserving verification, split integrity and publication rights.
