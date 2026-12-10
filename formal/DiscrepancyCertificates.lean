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
  | cons h t ih => simp [dangling] at ih ⊢; exact ih

def difference (a b : List Nat) : List Nat :=
  a.filter (fun x => !b.contains x)

theorem partitionWitness :
    difference [22] [2] = [22] ∧ difference [2] [22] = [2] := by decide

end DiscrepancyCertificates
