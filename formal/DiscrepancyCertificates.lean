/-!
Finite observations over literal addresses, not interpretation of Malaysian law.
The Python scanner separately verifies pinned source blobs and token offsets.
-/
namespace DiscrepancyCertificates

inductive AddressStatus where
  | unresolved | agrees | disagrees
  deriving DecidableEq, Repr

def compareAddress (heading bodyAddr : Option String) : AddressStatus :=
  match heading, bodyAddr with
  | some h, some b => if h = b then .agrees else .disagrees
  | _, _ => .unresolved

theorem absentBodyUnresolved (h : Option String) :
    compareAddress h none = .unresolved := by cases h <;> rfl

theorem absentHeadingUnresolved (b : Option String) :
    compareAddress none b = .unresolved := by cases b <;> rfl

theorem identicalAddressAgrees (s : String) :
    compareAddress (some s) (some s) = .agrees := by simp [compareAddress]

theorem differentAddressDisagrees (h b : String) (neq : h ≠ b) :
    compareAddress (some h) (some b) = .disagrees := by simp [compareAddress, neq]

-- A1594 section 74, literal tokens observed on the two source pages.
theorem a1594EnglishDisagreement :
    compareAddress (some "91DE") (some "90DE") = .disagrees := by decide

theorem a1594MalayAgreement :
    compareAddress (some "91DE") (some "91DE") = .agrees := by decide

def dangling (references deleted : List Nat) : List Nat :=
  references.filter (fun x => deleted.contains x)

-- Act 176, section 2's domestic references to the four listed slots.
theorem exciseDeletedReference :
    dangling [20, 24, 25, 35] [24] = [24] := by decide

theorem exciseOtherSlotsNotDeleted :
    dangling [20, 25, 35] [24] = [] := by decide

theorem noDeletedSlots (refs : List Nat) :
    dangling refs [] = [] := by
  induction refs with
  | nil => rfl
  | cons h t ih => simp [dangling]

def difference (a b : List Nat) : List Nat :=
  a.filter (fun x => !b.contains x)

theorem partitionWitness :
    difference [22] [2] = [22] ∧ difference [2] [22] = [2] := by decide

end DiscrepancyCertificates

/- Exact status and evidence-collection properties of the literal model,
   separate from the Python source-span, role and byte checks. -/
namespace DiscrepancyCertificates

theorem compare_address_agrees_iff (heading body : Option String) :
    compareAddress heading body = .agrees ↔
      ∃ literal : String, heading = some literal ∧ body = some literal := by
  cases heading <;> cases body <;> simp [compareAddress]
  all_goals
    rename_i h b
    by_cases eq : h = b
    · subst b; simp
    · simp [eq, Ne.symm eq]

theorem compare_address_disagrees_iff (heading body : Option String) :
    compareAddress heading body = .disagrees ↔
      ∃ h b : String, heading = some h ∧ body = some b ∧ h ≠ b := by
  cases heading <;> cases body <;> simp [compareAddress]
  all_goals
    rename_i h b
    by_cases eq : h = b <;> simp [eq]

theorem compare_address_unresolved_iff (heading body : Option String) :
    compareAddress heading body = .unresolved ↔ heading = none ∨ body = none := by
  cases heading <;> cases body <;> simp [compareAddress]
  all_goals
    rename_i h b
    by_cases eq : h = b <;> simp [eq]

theorem compare_address_symmetric (heading body : Option String) :
    compareAddress heading body = compareAddress body heading := by
  cases heading <;> cases body <;> simp [compareAddress]
  all_goals
    rename_i h b
    by_cases eq : h = b
    · subst b; rfl
    · simp [eq, Ne.symm eq]

def verifyAddressClaim (heading body : Option String) (status : AddressStatus) : Bool :=
  decide (compareAddress heading body = status)

theorem accepted_address_claim_iff (heading body : Option String) (status : AddressStatus) :
    verifyAddressClaim heading body status = true ↔ compareAddress heading body = status := by
  simp [verifyAddressClaim]

theorem accepted_address_claim_unique (heading body : Option String) (a b : AddressStatus)
    (ha : verifyAddressClaim heading body a = true)
    (hb : verifyAddressClaim heading body b = true) : a = b :=
  ((accepted_address_claim_iff heading body a).mp ha).symm.trans
    ((accepted_address_claim_iff heading body b).mp hb)

theorem resolved_pair_cannot_claim_unresolved (heading body : String) :
    verifyAddressClaim (some heading) (some body) .unresolved = false := by
  simp [verifyAddressClaim, compare_address_unresolved_iff]

theorem matching_pair_cannot_claim_disagreement (literal : String) :
    verifyAddressClaim (some literal) (some literal) .disagrees = false := by
  simp [verifyAddressClaim, compareAddress]

theorem different_pair_cannot_claim_agreement (heading body : String) (neq : heading ≠ body) :
    verifyAddressClaim (some heading) (some body) .agrees = false := by
  simp [verifyAddressClaim, compareAddress, neq]

theorem dangling_member_iff (references deleted : List Nat) (id : Nat) :
    id ∈ dangling references deleted ↔ id ∈ references ∧ id ∈ deleted := by
  simp [dangling]

theorem difference_member_iff (a b : List Nat) (id : Nat) :
    id ∈ difference a b ↔ id ∈ a ∧ id ∉ b := by
  simp [difference]

theorem both_differences_empty_iff (a b : List Nat) :
    difference a b = [] ∧ difference b a = [] ↔
      ∀ id : Nat, id ∈ a ↔ id ∈ b := by
  constructor
  · rintro ⟨ab, ba⟩ id
    constructor
    · intro ha
      by_cases hb : id ∈ b
      · exact hb
      · have witness := (difference_member_iff a b id).mpr ⟨ha,hb⟩
        simp [ab] at witness
    · intro hb
      by_cases ha : id ∈ a
      · exact ha
      · have witness := (difference_member_iff b a id).mpr ⟨hb,ha⟩
        simp [ba] at witness
  · intro same
    constructor
    · cases h : difference a b with
      | nil => rfl
      | cons id tail =>
        have witness : id ∈ difference a b := by rw [h]; simp
        obtain ⟨ha,hb⟩ := (difference_member_iff a b id).mp witness
        exact False.elim (hb ((same id).mp ha))
    · cases h : difference b a with
      | nil => rfl
      | cons id tail =>
        have witness : id ∈ difference b a := by rw [h]; simp
        obtain ⟨hb,ha⟩ := (difference_member_iff b a id).mp witness
        exact False.elim (ha ((same id).mpr hb))

theorem partition_membership_blind_to_duplicates :
    difference [1,1] [1] = [] ∧ difference [1] [1,1] = [] ∧
      [1,1].length ≠ [1].length := by decide

end DiscrepancyCertificates
