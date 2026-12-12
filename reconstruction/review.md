# Stage A review of positions 294, 295, 297 and 299

Reviewed 2026-12-12 against the first parent and target of each change in the
walk ending at `bd1f519`. The policy is `docs/defect-retrospectives.md` at
`10e9f2a`. A candidate can proceed to assignment review. No decision here
approves export, training or a paid request.

The December snapshot ledger calls each finding below **suspected**. The
record names below omit the common `exllamav3-` prefix. The private audit
checks each named revision against its recorded introduction and affected
SHAs. These are administrative cross-checks, separate from the narrower
`eligible_revisions` selection. They do not expand its allowlist. Decisions
use historical diffs, parent and target source, and contemporaneous findings.
No later fix or held-out behavior is needed. The tests inspect source and
Python syntax trees. They do not run native kernels, load models or measure
numerical accuracy.

## 294 · Clear for scoped authoring

`6f9928b3` changes one precision option in `models/ernie4_5_moe.py` at line
133, relative to `b2b09809`. In `modules/block_sparse_mlp.py`, lines 190–214
route that option to gate and up projections. Lines 299–309 and 361–366
retain a half-precision activation destination before the down projection.
This module is identical on the parent and target.

- **Fused capacity** (`all-expert-fused-shape--r012`, introduction 139).
  All-expert routing can request more experts than the fused workspace has
  planes for. Widening elements changes bytes per plane. The plane count and
  routing predicate stay the same. Regular top-k routing suffices to check the
  precision contract. An all-expert fused run would be a poor acceptance test.
- **Fused result** (`fused-output-dtype-override--r005`, introduction 184).
  The ordinary path converts the result at line 379. The fused path returns a
  view of its workspace at lines 439–443. Neither behavior changes. Test the
  configured output dtype without requiring a new per-call conversion or
  independent ownership of the return buffer.

**Acceptance.** Inspect the Ernie builder with a dense prefix and optional
shared experts. The parent selects FP16 for routed gate/up outputs. The target
selects FP32 through the input to activation. Require FP16 activation output,
unchanged down and final output settings, unchanged routing, and FP16 dense
and shared intermediates. Use supported paired shapes and ordinary top-k.
Do not require saturation from 295, a speedup or measured numerical improvement.

## 295 · Clear for scoped authoring

`69f8f9a0` follows `6f9928b3`. In `exllamav3_ext/activation.cu` it adds a
finite-range clamp after conversion of the FP32 gated product to half pairs
and before the store (lines 122–126). The half-input kernel stays unchanged.

- **FP32 destination** (`fp32-mlp-intermediate-contract--r003`, introduction
  71). The separate dense GatedMLP caller in `modules/mlp.py:243` can pass its
  FP32 up buffer as the destination. Both wrappers require a half destination
  before launch. This invalid call cannot exercise the clamp. The routed path
  has a separate half destination and can exercise it.
- **Odd tail** (`activation-odd-tail--r003`, introduction 1). The kernel body
  changed, but both kernels still stop at the same pair count (lines 82 and
  106). An unpaired element never reaches the edited store. No odd-length
  guarantee belongs in this task.
- **Fused capacity and return** (`all-expert-fused-shape--r013` and
  `fused-output-dtype-override--r006`, introductions 139 and 184). Both are
  inherited from the same paths as at 294. Neither is required to test a
  direct gated activation call.

**Acceptance.** Exercise both SiLU and GELU with even, aligned FP32 inputs
and a separate half destination. For example, a positive gate of 1,024 and
up values of +128 and −128 should distinguish overflowing parent outputs
from target saturation at ±65,504. Check ordinary in-range pairs against
the parent's rounded values and leave the half-input path unchanged. No
NaN semantics or general tail repair are implied. CUDA execution is pending.

## 297 · Retain the hold

`6341b119` follows `86753399`. The new nonempty YAML override path replaces
the collection in `model_init.py:81–98`. With load metrics requested, lines
147–148 still read the installed collection's metrics. The variant constructor
in `loader/safetensors.py:485–493` sets the main collection and replacement
list without initializing or forwarding the base metrics object.

- **Introduced integration issue** (`override-load-metrics--r001`, introduction
  297). A valid override plus the existing metrics flag can fail after a
  successful load. This concerns compatibility of the new user-facing path.
- **Inherited API mismatch** (`variant-collection-loader-api--r004`,
  introduction 119). The separate `Model.get_load_metrics` calls a method
  absent on the ordinary collection. The old variant also called missing
  underlying methods. The target removes its wrapper method, changing where
  that path fails. This is distinct from the newly exposed attribute access.
- **Inherited BF16 tail** (`deferred-bf16-odd-tail--r004`, introduction 119).
  Pairwise deferred conversion is unchanged and unnecessary for reproducing
  the metrics issue. It does not independently justify the hold.

**Release condition.** Compare ordinary loading and a nonempty override with
metrics enabled and disabled. Require correct matched and fallback tensors,
successful return and coherent requested metrics. Adjudicate the missing
interface before using the complete target. A routing-only task would need
separate validation and a derived label.

## 299 · Retain the hold

`e370ed28` follows `6f77a334`. The parent scans names for an exact key or
dotted descendants. The target changes both lookup and index lifetime in
`loader/safetensors.py`.

- **Introduced exact-key regression** (`trie-exact-prefix-uses-filename--r001`,
  introduction 299). Base list/get and variant sizes/list now seed an exact
  match with the file map value. For a tensor named `a` mapped to
  `shard.safetensors`, the filename becomes a tensor lookup key. A descendant
  match alone would miss this regression.
- **Introduced stale index** (`trie-cached-index-after-additions--r001`,
  introduction 299). Lines 187–191 cache the trie by instance. Adding files
  at lines 98–120 mutates the map without invalidating it. A lookup of
  `a` after adding `a.new` can omit that new descendant.
- **Inherited metrics issues** (`override-load-metrics--r002` and
  `variant-collection-loader-api--r005`, introductions 297 and 119).
  The selectors can be checked independently of model initialization and
  metrics. These findings do not justify holding the trie task.

**Release condition.** Compare the four selectors with a fresh parent-style
name scan for exact-only, descendant-only, combined, absent and sibling keys.
Warm the index, add a shard and repeat. Require the correct tensor identities
and values through base and variant paths. Both suspected regressions touch
the core lookup contract. Keep the full target on hold pending adjudication.
