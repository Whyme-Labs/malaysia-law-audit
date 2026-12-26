# Amendment replay: general structural order and identity invariants

Research continuation of [v0.31 immutable amendment replay](amendment-replay-v31.md).
The pinned Lean kernel now checks unbounded properties of the existing
structural slot model, rather than only its finite examples. This is
not a proof of legal commencement, chronological precedence, source
authenticity, actual law or equivalence to the Python engine.

## Kernel-checked results

The extension retains all original definitions and theorems unchanged.

- General `mark_deleted_idempotent`, `mark_deleted_commutes` and
  `active_deleted_filter`: the bit-setting deletion transformation is
  idempotent, commutes with another bit-setting deletion, and removes
  only matching active IDs from the active-ID list. This transformation
  is not a permission to repeat a real replay event; the Python
  transition separately rejects deletion of an already inactive slot.
- `insert_after_none_iff` and `insert_none_iff`: unguarded insertion
  returns none exactly when the anchor is absent; guarded insertion
  returns none exactly when the new ID is already present (including
  tombstones) or the anchor is absent.
- `insert_mark_deleted_commutes`: if the deletion target differs from
  the new ID, inserting against the preserved positional anchor
  after marking a deletion has the same optional slot result as
  inserting first and marking the deletion afterward.

```lean
theorem insert_mark_deleted_commutes (target anchor : Nat) (newSlot : Slot)
    (xs : List Slot) (fresh : newSlot.id ≠ target) :
    insert anchor newSlot (markDeleted target xs) =
      (insert anchor newSlot xs).map (markDeleted target)
```

- `insert_preserves_unique_ids` and `insert_preserves_existing_slots`:
  a successful guarded insertion preserves distinct IDs when the input
  IDs were distinct, and preserves every complete pre-existing slot
  in relative order. The supporting permutation theorem shows the
  output has exactly the previous IDs plus the new ID. The earlier
  deletion-ID theorem already preserves the ordered identity vector.
- `independent_insert_commutes`: two guarded insertions commute on the
  optional slot result when their anchors are different, both new IDs
  are distinct and absent initially, and neither new ID is the other
  operation's anchor.

```lean
theorem independent_insert_commutes (a b : Nat) (x y : Slot) (xs : List Slot)
    (different : a ≠ b) (notNewB : x.id ≠ b) (notNewA : y.id ≠ a)
    (differentNew : x.id ≠ y.id) (freshX : x.id ∉ ids xs) (freshY : y.id ∉ ids xs) :
    (insert a x xs).bind (insert b y) =
      (insert b y xs).bind (insert a x)
```

Two new closed controls, `deleting_new_identity_need_not_commute` and
`newly_inserted_anchor_order_matters`, show why the dependency guards
matter. The original same-anchor counterexample also remains. The
proof does not infer an effective chronology from mathematical
commutation, nor equate histories with different event order.

The Lean abstraction has only Slot ID and active bit, with first-match
positional insertion on arbitrary lists. It does not itself validate
input uniqueness, source scope, event history, dates or jurisdiction.
The Python engine validates initial IDs; the uniqueness theorem above
explicitly requires valid input uniqueness. No claim of generalized
Python program equivalence or permission to perform these legal edits.

## Exact kernel and mutation checks

Base audit commit `fba9fe658ea70fdf3eeece0d17852e14dc86a683`.
Original `formal/AmendmentReplay.lean` blob
`c1c4a2dbf98aa6fc81f11dde8dac721c932c650c`; extended blob
`f46c1ba12c2eaa9855abea6c32cb1445d29fa06e`.
Official hash-verified Lean 4.24.0 Release, commit
`797c613eb9b6d4ec95db23e3e00af9ac6657f24b`, checked the extended
file in 1.67 seconds elapsed, exit 0 with no warnings. All 17 new
theorem dependencies reported only Lean's standard axioms or none;
no introduced axioms or admitted proofs. The existing stack gate
`amendment_replay_lean_kernel` already checks this file.

Three synthetic omission controls modified separate disposable
copies of the old and extended file only:

| Mutation | Old gate | Extended gate |
| --- | ---: | ---: |
| Mark unrelated slot ID 99 inactive in deletion | exit 0 | exit 1 (3 errors) |
| Mark unrelated preceding slot ID 99 inactive during insertion | exit 0 | exit 1 (7 errors) |
| Arbitrarily refuse anchor ID 99 at guarded insertion | exit 0 | exit 1 (9 errors) |

These mutations demonstrate that the stronger proofs expose omissions
not covered by the earlier finite examples and deletion-ID proof.

## Independent strict-replay regression

Exact Python engine blob `82ea6ab4587edd266d5820ce09dbfc32a5a716f9`;
the seven code file pins appear in
`scripts/verify_amendment_chain_orders.py` and are checked before
engine import. The existing 15 v0.31 self-tests passed in normal and
optimized modes. The new bounded checker constructs every absent,
active and inactive state and every order of up to four synthetic
initial IDs, with two independently fresh IDs. It constructs expected
complete slot journals independently and runs both supplied orders
through the real `strict_replay` entry point, under explicit synthetic
same-date schedules. It checks every success against the exact slot
journal and active IDs, while checking the chronological event-order
records **separately**. A rejected pair must expose no successful
state or timeline, only a diagnostic prefix. Initial snapshots stay
unchanged throughout.

| Synthetic pair class | Pairs | Both succeed | Both reject |
| --- | ---: | ---: | ---: |
| Delete, then insert / reverse | 20,256 | 8,072 | 12,184 |
| Independent insertions | 15,192 | 11,712 | 3,480 |

Across 633 initial states and 70,896 strict-replay calls, all checks
passed. In 2,216 successful delete/insert pairs, the deleted identity
was the positional anchor. For 10,448 rejected delete/insert and
3,168 rejected independent-insert pairs, the diagnostic prefix lengths
differed by order, reinforcing why a failed prefix is not a result.
Normal and optimized receipts were byte-identical, metadata-only
SHA-256 `bc3d3c4b206bd4b2fce4844bf466a374210f172aac14f59661a51c5ee40b8d54`.
A harmless comment in a disposable engine copy caused exit 2, empty
stdout, in both modes, before import.

```sh
lean --version
lean formal/AmendmentReplay.lean
python3 -B amendment_replay_v31.py --self-test
python3 -B scripts/verify_amendment_chain_orders.py > chains.json
python3 -B -OO scripts/verify_amendment_chain_orders.py > chains-OO.json
cmp chains.json chains-OO.json
sha256sum chains.json
```

## Offline kernel suite scope

Before the new candidate, all eight tracked formal modules at the
exact base main commit compiled with the verified compiler. Separately,
all 66 generated Lean modules in retained historical research run
`48970761700` / artifact `16616020996` were kernel-checked without
fetching any legal corpus. The archived ZIP was SHA-256 verified
`d3deb8fa95afab0e6b62d8b9ea32150ed544bc38b04d0b20bf2195b6ce749d5d`.
All 74 file checks exited zero. The deterministic metadata receipt
(scope, filename and exit status; no timings or source text) has
SHA-256 `87d9062333b91cc9c1dfd9c4dcf965cb3b278844b29aee83aa40bec5bd384d00`.
This is **not** a fresh regeneration of the archived 66 from main or a
new full research stack run. No CI or workflow changes, legal-source
fetches or raw source redistribution. `legal_replay_eligible=false`.
