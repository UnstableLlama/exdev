# Stage A pilot · 12 December 2026

The default backend is [native Codex](native.md). Live generation is pending
terms, included-usage controls and model availability. Start with the offline
position 294 preview. The API backend requires explicit selection.

The design and run files are pinned to exdev `10e9f2a`. The December backup
journal has 1,187 approved entries and points to 1,188 next. The pinned Git
journal stops at 347. The 52 separately archived batches contain 1,291 manifests
for 1,169 positions (2–1,170), including retries. These counts describe different
inventories. All pilot positions are in the training range.

| Position | Upstream | Attempt | Change | Provisional decision |
| --- | --- | --- | --- | --- |
| 6 | 71632584 | 001 | Native include | Candidate for static checks only |
| 9 | 55673648 | 002 | Relative setup sources | Candidate, native build unverified |
| 12 | b0919fca | 001 | Proxy-error memory use | Exclude, confirmed return-name mismatch |
| 294 | 6f9928b3 | 001 | Ernie routed precision | Candidate for routed gate/up precision |
| 295 | 69f8f9a0 | 003 | Activation saturation | Candidate for paired FP32 inputs and FP16 destinations |
| 297 | 6341b119 | 001 | Tensor overrides | Hold for override and metrics compatibility |
| 299 | e370ed28 | 001 | Tensor file trie | Hold for exact matches and index invalidation |
| 300 | 4d0e5d3d | 001 | Ernie chat formatting | Candidate, verify BOS and stop IDs |

See the [individual review decisions](review.md) for acceptance criteria and ledger references.

## Evidence and limitations

The checkout lacked `.teacher`. Git contains the eight reviewed runs but lacks
their retrieval packets. The full backup holds the runs and shared blob data.
The pilot retrieval manifests come from the separate archives. Combining them
verified 2,730 distinct blobs against their names, including parent files,
historical shows, graph snapshots, external evidence and ancestor text. The
parent trees match Git modes and object IDs. The archived task shows match Git
headers and binary diffs. All seven files per selected run match the pinned Git
snapshot. Review hashes bind draft JSON, provenance and transcript. Six reviews
also supply separately checked verdict hashes. Positions 6 and 9 record review
decisions without those separate verdict hashes. Position 6 supplies its message
in the show. The 295 replacement journal row omits the SHA, supplied by the draft,
review, packet and upstream order. Keep 9-001 and 295-001/002 rejected. The
latter two run reviews still say pending. The journal records their rejection.

The private audit uses a provisional cutoff at position 950 and allows the first
950 upstream revisions and the exact issue 2 snapshot. The pinned selector
returned 24 eligible revisions. Nine incompatible or incomplete records were
quarantined before selection. Other evidence outside the allowlist remains out
of scope. The decisions above are conservative manual dispositions. Full ledger
review, cross-split overlap review, coverage and release decisions remain open.
Ancestor approval grants no training or export rights.

## Assistance and evidence

Use `--assistance independent` for the request, architecture, constraints and
observable criteria alone. The default `directed` adds parent resource pointers
with reasons and investigation suggestions. `guided` requires at least two ordered
steps and asks for a diagnostic comparison. All three levels leave implementation
to the student. The level changes the author prompt, schema and request hash.

The author gets the message, diff, existing changed files from the parent and
a ranked parent neighborhood. At 294 the parent sparse MLP implementation also
grounds the precision boundary. The score counts added and removed lines, plus
eight points per extra file and three per extra hunk. Scores through 10 use
16 paths and 28 edges, through 65 use 40 and 72, and higher scores use 96 and
160. Keep all supplied source paths. Favor calls, imports, inheritance, cross-file
links and symbols mentioned in the patch. Both ends of each selected edge must
resolve to selected parent paths. The private audit records counts and tier.
A path list does not give the author interactive access to the repository.

`contract.py` builds the strict JSON Schema for the API and local validator.
Student criteria have unique IDs. Each maps to one private check with evidence,
procedure, parent and reference expectations and execution environment.
The private review records reasons and groundedness, leakage and scope flags.
Only a consistent `accept` reaches the human review queue. `revise` and `hold`
go to quarantine. Final review must cover semantics, hidden solution hints,
historical scope and actual execution. No automated release follows.

## Reviewed Encyclopedia material

Disabled by default. Preparation writes a private, denied template at
`data/stage-a/encyclopedia-disabled.template.json`. This file cannot authorize
export. Keep decisions in a separate private copy. Each entry binds the target,
selected attempt, author model, reviewer and date, draft, packet and review
hashes, and field. Only `annotation.summary` can be included. A separate
documented OpenAI authoring decision must approve the exact text for historical
relevance, rights and provider use before recording its decision ID and setting
`approved` to true. Retrieval approval alone is insufficient.

The optional `--encyclopedia-permits PATH` requires the complete pilot mapping.
Missing approvals, mismatched provenance and altered artifacts fail closed.
Only the approved summary is added to model evidence. Provenance stays in the
local request identity and accounting records. Live use also requires the
permit file SHA-256 in `encyclopedia_permits_sha256` in the spend approval.
No permission extends to student context, targets, training or redistribution.
Do not send the audit, backup, raw transcripts, private reviews or ledger.
Retain ATTRIBUTION.md, LICENSES/exllamav3-MIT.txt and applicable additional
notices for any authorized export. Freeze a uniform approved recipe across splits.

## Reproduce from the repository root

The ignored `data/stage-a/` cache is private. The first three commands below
are for rebuilding an absent cache. Set WALK_ARCHIVE to the directory containing
the December full-backup and packet-manifests directories and the checksum.

```sh
git clone --bare --single-branch --no-tags https://github.com/turboderp-org/exllamav3.git data/stage-a/upstream.git
python3 -m pip install --target data/stage-a/lib zstandard==0.23.0
PYTHONPATH=data/stage-a/lib python3 -m reconstruction.archive "$WALK_ARCHIVE"
python3 -m reconstruction.prepare
python3 -m reconstruction.generate --dry-run --position 294 --workers 1
python3 -m reconstruction.preview --position 294
python3 -m unittest discover -s reconstruction -v
```

Inspect the private audit, parents, author inputs and dry-run report under
`data/stage-a/`. The native preview writes Markdown, argv, stdin and schema
under `preview/codex/`. It estimates input from message and schema character counts.
No credentials are needed. Four source inspection tests require the local clone.

## Optional API backend · documentation checked 2026-12-12

Explicitly pass `--backend api` to generate or preview for this adapter only.
Its dry run accepts `--estimate-rates 8000 40000`. The API preview contains
the exact JSON body under `preview/`. Approval hashes differ by backend.

OpenAI documents [GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra)
for [Chat Completions and Responses](https://developers.openai.com/api/docs/changelog).
This runner uses `POST /v1/chat/completions` with strict structured outputs,
`store=false`, model `gpt-6.3-astra` and no fallback. The model ID is an alias.
The returned model is recorded. Fixed `--reasoning` settings are low, medium
(default), high, xhigh and max. Persistent reasoning in Responses omits the
fixed effort. This runner uses independent synchronous requests only.

[Text pricing](https://developers.openai.com/api/docs/pricing) in USD per million tokens

| Standard context | Input | Cached input | Output | Cache write 30 min / 12 h |
| --- | ---: | ---: | ---: | ---: |
| Up to 272,000 input tokens | 8 | 0.40 | 40 | 10 / 20 |
| Above 272,000, entire request | 16 | 0.80 | 60 | 20 / 40 |

Batch is half Standard and Fast is twice Standard. Neither is requested.
`--estimate-rates` takes integer nanodollars per token. Use 8000 and 40000 for
short Standard uncached text. The live cap check rejects rates below those
and blocks requests whose conservative input allowance exceeds 272,000.
Flat-rate estimates exclude cache savings and any extra service charges.
Verify project access, actual terms and applicable rates before spending.
No authenticated account access or generation was tested.

## API live controls

No approval file is provided. Live dispatch requires `--live APPROVAL_JSON`,
the same Astra model, and OPENAI_API_KEY in the environment. The private
approval must specify `backend` as `api`, the SHA-256 of audit.json as `audit_sha256`, a nonempty
`approved_hashes` list from the dry run, `rates_nusd_per_token` as two positive
integers and a positive integer `cap_nusd`. It must explicitly affirm
`authorize_spend`, `astra_access_verified`, `billing_verified`, `terms_verified`,
`mechanical_export_approved` and `defect_and_split_review_complete`. Review the
actual account, project, grant expiry, price tiers and endpoint first. Holds and
exclusions cannot be overridden by that file.

The budget covers the local charges directory across resumptions. Use conservative
maximum applicable rates. The batch reserves request bytes plus 1,024 framing
tokens and 8,000 completion tokens including reasoning per job before sending. This is a local
estimate. Enforce a provider cap independently. Usage-based costs use configured
flat rates and omit discounts. An exclusive lock guards concurrent launches.
Workers default to three. Each job is checkpointed before dispatch. Existing
hashes are skipped, including uncertain charges after interruption. Reconcile
timeouts or crashes with provider records before considering a retry. Inspect
`charges/reports/usage.json` and individual job records. Malformed or leaky
responses retain usage charges. Student and private outputs are separate,
ordered by position in the report and pending human review. No automatic
training, publication, or student sampling follows.
