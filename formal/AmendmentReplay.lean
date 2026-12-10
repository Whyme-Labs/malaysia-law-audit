/- Independent finite structural abstraction of v0.31.  IDs are synthetic Nat
   labels, not authoritative Malaysian legal text.  No dates, legal effect,
   version contents, or equivalence to the full Python engine are proved. -/
namespace AmendmentReplay
structure Slot where
  id : Nat
  active : Bool
  deriving DecidableEq, Repr

def ids : List Slot → List Nat
  | [] => []
  | s :: xs => s.id :: ids xs

def activeIds : List Slot → List Nat
  | [] => []
  | s :: xs => if s.active then s.id :: activeIds xs else activeIds xs

def markDeleted (target : Nat) : List Slot → List Slot
  | [] => []
  | s :: xs => { s with active := s.active && !(s.id == target) } :: markDeleted target xs

theorem delete_preserves_all_slot_ids (target : Nat) (xs : List Slot) :
    ids (markDeleted target xs) = ids xs := by
  induction xs with
  | nil => rfl
  | cons s xs ih => simp [markDeleted, ids, ih]

theorem delete_preserves_anchor_membership (target anchor : Nat) (xs : List Slot) :
    (ids (markDeleted target xs)).contains anchor = (ids xs).contains anchor := by
  rw [delete_preserves_all_slot_ids]

def insertAfter (anchor : Nat) (newSlot : Slot) : List Slot → Option (List Slot)
  | [] => none
  | s :: xs =>
    if s.id == anchor then some (s :: newSlot :: xs)
    else (insertAfter anchor newSlot xs).map (fun tail => s :: tail)

def insert (anchor : Nat) (newSlot : Slot) (xs : List Slot) : Option (List Slot) :=
  if (ids xs).contains newSlot.id then none else insertAfter anchor newSlot xs

def destructiveDelete (target : Nat) (xs : List Slot) : List Slot :=
  xs.filter (fun s => !(s.id == target))

def before : Slot := { id := 109, active := true }
def anchorSlot : Slot := { id := 1100, active := true }
def tombstone : Slot := { id := 1100, active := false }
def newSlot : Slot := { id := 1101, active := true }
def sibling : Slot := { id := 1102, active := true }
def afterSlot : Slot := { id := 111, active := true }
def initial : List Slot := [before, anchorSlot, afterSlot]

-- Act 683 conditional local shape: delete 110A; insert 110B after 110A.
theorem deletion_keeps_position :
    markDeleted 1100 initial = [before, tombstone, afterSlot] := by decide

theorem deleted_slot_not_active :
    activeIds (markDeleted 1100 initial) = [109, 111] := by decide

theorem insertion_after_tombstone :
    insert 1100 newSlot (markDeleted 1100 initial) =
      some [before, tombstone, newSlot, afterSlot] := by decide

theorem conditional_pair_commutes_on_slots :
    insert 1100 newSlot (markDeleted 1100 initial) =
      (insert 1100 newSlot initial).map (markDeleted 1100) := by decide

theorem destructive_mutant_loses_anchor :
    insert 1100 newSlot (destructiveDelete 1100 initial) = none := by decide

theorem inactive_identity_cannot_be_reused :
    insert 109 anchorSlot (markDeleted 1100 initial) = none := by decide

theorem nonexistent_anchor_rejected :
    insert 900 newSlot initial = none := by decide

theorem duplicate_active_identity_rejected :
    insert 109 anchorSlot initial = none := by decide

theorem insertion_creates_new_position :
    insert 1101 sibling initial = none ∧
    ((insert 1100 newSlot initial).bind (insert 1101 sibling)) =
      some [before, anchorSlot, newSlot, sibling, afterSlot] := by decide

theorem same_anchor_order_can_differ :
    (insert 1100 newSlot initial).bind (insert 1100 sibling) ≠
      (insert 1100 sibling initial).bind (insert 1100 newSlot) := by decide

end AmendmentReplay
