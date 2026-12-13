# Stage A with native Codex

## Readiness on December 12, 2026

The offline pilot is position 294 with one worker. The general default is three
workers. Live generation remains paused. On December 12, 2026, Codex 0.177.3
reported ChatGPT authentication. Both the bundled catalog and the refreshed
catalog listed `gpt-6.3-astra` with medium reasoning. Catalog visibility does
not prove successful inference, the Pro tier or remaining allowance.

### Dedicated reconstruction CLI

Install the native executable from the [OpenAI 0.177.3 release](https://github.com/openai/codex/releases/tag/rust-v0.177.3)
at `~/.local/opt/codex-0.177.3/bin/codex`. The macOS ARM64 archive used here is
`codex-aarch64-apple-darwin.tar.gz`, SHA-256
`f6b0aa9a547a3e51c160103e7bc75d5070842e8986d9b134b52d25ee4b70ba34`.
Keep the teacher walk's PATH installation and version check at 0.167.0.
Reconstruction resolves the versioned path from the home directory and uses
that absolute path for the version, login, model catalog and every exec process.
A missing binary or version mismatch stops preflight without a PATH fallback.
The version and argv contribute to the native request key. Regenerate dry runs
and review new keys after changing the executable.

Run these checks without starting a model turn.

```sh
"$HOME/.local/opt/codex-0.177.3/bin/codex" debug models --bundled
python3 -c 'from reconstruction.native import preflight; preflight()'
```

### Terms and included usage

The stated use is to teach small specialized models for local use. The author
writes assignments and private checks. Only verified student responses would
receive supervised loss. This review makes no finding that the local models
compete with OpenAI.

- The [noninteractive guide](https://developers.openai.com/codex/noninteractive/)
  describes saved-login automation, JSONL events and structured output.
  The [authentication guide](https://developers.openai.com/codex/auth/)
  recommends API keys for programmatic workflows. Neither document explicitly
  grants training-dataset collection rights.
- The [consumer Terms of Use](https://openai.com/policies/terms-of-use/)
  restrict automated or programmatic extraction of output. They separately
  restrict using output to develop competing models. The Codex section of the
  [Service Terms](https://openai.com/policies/service-terms/) discusses third-party
  licenses. I found no express resolution of how collecting assignments through
  native exec for a local training corpus fits the extraction restriction.
  Document applicable permission or clarification covering this use before a live
  pilot. Revisit publication separately if the intended use changes.
- [Personal plan credits](https://help.openai.com/en/articles/12642688-using-credits-for-flexible-usage-in-chatgpt-personal-plans)
  may be consumed automatically after included usage. Disabling automatic
  purchases alone does not protect an existing balance. No documented
  per-exec included-only switch was established. Require an effective
  account-side control or verified account state preventing additional charges,
  including credits, paid resets and reloads, before dispatch. A local limit
  error can arrive too late to prevent account-side spending.

These are unresolved live prerequisites. No clearance file is included.
The runner cannot independently verify legal permissions or billing controls.
A string in configuration records a decision and cannot create that permission.

## Offline pilot

Run from the repository root with the [prepared cache](README.md).

```sh
python3 -m reconstruction.generate --dry-run --position 294 --workers 1
python3 -m reconstruction.preview --position 294
python3 -m unittest discover -s reconstruction -v
```

Inspect `data/stage-a/codex-dry-run.json` and `data/stage-a/preview/codex/000294.*`.
The JSON records argv, stdin, schema and CLI version. The text and schema files
contain the exact inputs. Codex supplies its own system instructions. There is
no HTTP request body or API price estimate for ChatGPT. The author recipe,
evidence and review checks are shared with the optional API backend.

## Dispatch and recovery

Both commands default to `--backend codex`. Use `--position` to select one
assignment. The first pilot uses 294 and `--workers 1`. For independent tasks,
`--workers` defaults to three and accepts 1–8. The CLI runner only permits
GPT-6.3 Astra and medium reasoning. Every dispatch creates a fresh temporary
working directory containing the schema, starts an ephemeral read-only
`codex exec` without resume, and supplies the evidence over stdin. It ignores
user config and disables project instructions, memory, shell, search, plugins,
hooks and delegation. It inherits login location and basic process settings
without copying credentials or passing API keys. The empty directory isolates
task context. It is not an OS-level filesystem jail. Tool events invalidate
the result. Runtime configuration and server reporting still need verification
in a permitted pilot.

Live operation requires `--live` pointing at a private approval with
`backend` set to `codex`, `subscription_only` true, documentary references
in `dataset_terms_clearance` and `included_usage_only_control`, `audit_sha256`,
and a nonempty `approved_hashes` list of native candidate keys. Confirm
`terms_verified`, `mechanical_export_approved` and `defect_and_split_review_complete`.
Optional enrichment has a separate hash-bound release gate. A live preflight
checks CLI version, ChatGPT login and the exact catalog entry with medium
reasoning. The runner never falls back to an API key or another model.

The native request hash covers argv, prompt, schema, version, target, evidence
packet and enrichment identity. A directory lock and per-hash reservations
prevent concurrent duplicates. Existing checkpoints are skipped. Independent
workers run in bounded waves. A reported limit, failed invocation, unexpected
model or missing model confirmation stops later waves. In-flight jobs finish.
No automatic retries, account changes, resets or purchases occur. A model
mismatch is rejected. If the CLI omits the actual model, the result stays
quarantined even when the schema passes. Inspect the runtime before expanding.

Check `data/stage-a/codex-runs/reports/usage.json` for raw token categories,
unknown usage, status, elapsed time and unscheduled request keys. Cached and
reasoning counts are breakdowns, not extra tokens. The local reports do not
measure remaining Pro quota. Reconcile interrupted or limited checkpoints
before listing their hashes in `reconciled_stop_hashes` to release remaining
jobs after a reset. That list does not replay the stopped jobs. The private
`pending-review.json` contains only student records for the approved selection
in chronological order, with administrative keys outside each student object.
Private checks remain separate. Human verification is still required.

## Reuse assessment

At `3834217`, `teacher/codex_transport.py` launches a Linux-isolated app-server
and `teacher/codex_adapter.py` binds dynamic historical tools and an editorial
schema to a restricted teacher model list. Its JSON-RPC runtime confirmation
does not transfer to exec JSONL. `orchestration/run_ahead.py` reserves and
publishes chronological walk entries and mutates the review journal. Running
it for independent assignment generation would mix two approval processes.
Stage A instead reuses its existing snapshot reconciliation, adaptive context,
strict schema, validator and atomic writes. It adapts the teacher's isolation,
reservation and usage checks without changing teacher code or walk state.
