# Stage A pilot · 12 December 2026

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

Only the local mechanical preview is built. Each request contains the message,
reference diff, parent path list, parent versions of existing changed files and up to 120
incident parent graph edges. Position 294 also includes the parent sparse MLP
implementation so the author can verify the precision boundary. Full parent tree maps and content are available
locally. The preview omits reviewed prose pending permission. It does not provide
interactive tree access. Before generation either approve a uniform mechanical
recipe across splits or defer until a reviewed evidence recipe is authorized.
Never send the audit, full backup, raw transcripts or ledger to the author.
Retain ATTRIBUTION.md, LICENSES/exllamav3-MIT.txt and applicable additional
notices for any authorized export.

## Reproduce from the repository root

The ignored `data/stage-a/` cache is private. The first three commands below
are for rebuilding an absent cache. Set WALK_ARCHIVE to the directory containing
the December full-backup and packet-manifests directories and the checksum.

```sh
git clone --bare --single-branch --no-tags https://github.com/turboderp-org/exllamav3.git data/stage-a/upstream.git
python3 -m pip install --target data/stage-a/lib zstandard==0.23.0
PYTHONPATH=data/stage-a/lib python3 -m reconstruction.archive "$WALK_ARCHIVE"
python3 -m reconstruction.prepare
python3 -m reconstruction.generate --dry-run --model gpt-5-2025-08-07
python3 -m reconstruction.preview --position 294 --model gpt-5-2025-08-07
python3 -m unittest discover -s reconstruction -v
```

The example model is a preview choice only. The preview writes a readable
request and exact HTTP body under `data/stage-a/preview/`. Token counts are
character-based estimates. Neither preview nor dry run needs credentials.
The four historical tests require the local upstream clone.

Inspect `audit.json`, `parents/`, `author/` and `dry-run.json` under the cache.
The dry run makes no network calls. Supply a pinned `--model` to bind the request
hashes. Optional `--estimate-rates INPUT OUTPUT` takes integer nanodollars per
token (1 USD per million tokens equals 1,000 nUSD per token). No price or
account is assumed. The adapter targets OpenAI Chat Completions with JSON mode.
Model compatibility, credentials, account, credits and rates remain unverified.

## Live controls

No approval file is provided. Live dispatch requires `--live APPROVAL_JSON`,
the same pinned model, and OPENAI_API_KEY in the environment. The private
approval must specify the SHA-256 of audit.json as `audit_sha256`, a nonempty
`approved_hashes` list from the dry run, `rates_nusd_per_token` as two positive
integers and a positive integer `cap_nusd`. It must explicitly affirm
`authorize_spend`, `billing_verified`, `terms_verified`,
`mechanical_export_approved` and `defect_and_split_review_complete`. Review the
actual account, project, grant expiry, price tiers and endpoint first. Holds and
exclusions cannot be overridden by that file.

The budget covers the local charges directory across resumptions. Use conservative
maximum applicable rates. The batch reserves request bytes plus 1,024 framing
tokens and 3,000 completion tokens per job before sending. This is a local
estimate. Enforce a provider cap independently. Usage-based costs use configured
flat rates and omit discounts. An exclusive lock guards concurrent launches.
Workers default to three. Each job is checkpointed before dispatch. Existing
hashes are skipped, including uncertain charges after interruption. Reconcile
timeouts or crashes with provider records before considering a retry. Inspect
`charges/reports/usage.json` and individual job records. Malformed or leaky
responses retain usage charges. Student and private outputs are separate,
ordered by position in the report and pending human review. No automatic
training, publication, or student sampling follows.
