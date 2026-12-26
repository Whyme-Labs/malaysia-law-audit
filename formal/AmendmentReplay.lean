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

/- General structural replay properties, not a version-journal or temporal
   replay proof. The Python engine separately rejects invalid initial states. -/
namespace AmendmentReplay

theorem mark_deleted_idempotent (target : Nat) (xs : List Slot) :
    markDeleted target (markDeleted target xs) = markDeleted target xs := by
  induction xs with
  | nil => rfl
  | cons s xs ih =>
    by_cases h : s.id = target <;> simp [markDeleted, h, ih]

theorem mark_deleted_commutes (a b : Nat) (xs : List Slot) :
    markDeleted a (markDeleted b xs) = markDeleted b (markDeleted a xs) := by
  induction xs with
  | nil => rfl
  | cons s xs ih =>
    simp [markDeleted, ih, Bool.and_assoc, Bool.and_left_comm, Bool.and_comm]

theorem insert_after_none_iff (anchor : Nat) (newSlot : Slot) (xs : List Slot) :
    insertAfter anchor newSlot xs = none ↔ (ids xs).contains anchor = false := by
  induction xs with
  | nil => simp [insertAfter, ids]
  | cons s xs ih =>
    by_cases h : s.id = anchor
    · simp [insertAfter, ids, h]
    · simp [insertAfter, ids, h, Ne.symm h, ih]

theorem insert_none_iff (anchor : Nat) (newSlot : Slot) (xs : List Slot) :
    insert anchor newSlot xs = none ↔
      (ids xs).contains newSlot.id = true ∨ (ids xs).contains anchor = false := by
  by_cases h : newSlot.id ∈ ids xs <;>
    simp [insert, h, insert_after_none_iff]

theorem insert_after_mark_deleted_commutes (target anchor : Nat) (newSlot : Slot)
    (xs : List Slot) (fresh : newSlot.id ≠ target) :
    insertAfter anchor newSlot (markDeleted target xs) =
      (insertAfter anchor newSlot xs).map (markDeleted target) := by
  induction xs with
  | nil => rfl
  | cons s xs ih =>
    by_cases h : s.id = anchor
    · have neq : (newSlot.id == target) = false := beq_eq_false_iff_ne.mpr fresh
      simp [insertAfter, markDeleted, h, neq]
    · simp [insertAfter, markDeleted, h, ih, Option.map_map, Function.comp_def]

theorem insert_mark_deleted_commutes (target anchor : Nat) (newSlot : Slot)
    (xs : List Slot) (fresh : newSlot.id ≠ target) :
    insert anchor newSlot (markDeleted target xs) =
      (insert anchor newSlot xs).map (markDeleted target) := by
  unfold insert
  rw [delete_preserves_all_slot_ids]
  by_cases h : newSlot.id ∈ ids xs <;>
    simp [h, insert_after_mark_deleted_commutes, fresh]


theorem active_deleted_filter (target : Nat) (xs : List Slot) :
    activeIds (markDeleted target xs) =
      (activeIds xs).filter (fun id => !(id == target)) := by
  induction xs with
  | nil => rfl
  | cons s xs ih =>
    by_cases h : s.id = target <;> cases ha : s.active <;>
      simp [markDeleted, activeIds, h, ha, ih]

theorem insert_after_ids_perm (anchor : Nat) (newSlot : Slot) (xs ys : List Slot)
    (edit : insertAfter anchor newSlot xs = some ys) :
    (newSlot.id :: ids xs).Perm (ids ys) := by
  induction xs generalizing ys with
  | nil => simp [insertAfter] at edit
  | cons s xs ih =>
    by_cases h : s.id = anchor
    · have out : s :: newSlot :: xs = ys := by simpa [insertAfter, h] using edit
      rw [← out]
      exact List.Perm.swap s.id newSlot.id (ids xs)
    · cases tail : insertAfter anchor newSlot xs with
      | none => simp [insertAfter, h, tail] at edit
      | some zs =>
        have out : s :: zs = ys := by simpa [insertAfter, h, tail] using edit
        rw [← out]
        exact (List.Perm.swap s.id newSlot.id (ids xs)).trans
          (List.Perm.cons s.id (ih zs tail))

theorem insert_preserves_unique_ids (anchor : Nat) (newSlot : Slot)
    (xs ys : List Slot) (valid : (ids xs).Nodup)
    (edit : insert anchor newSlot xs = some ys) : (ids ys).Nodup := by
  by_cases present : newSlot.id ∈ ids xs
  · simp [insert, present] at edit
  · have accepted : insertAfter anchor newSlot xs = some ys := by
      simpa [insert, present] using edit
    exact (insert_after_ids_perm anchor newSlot xs ys accepted).nodup
      (List.nodup_cons.mpr ⟨present, valid⟩)

theorem insert_after_preserves_slots (anchor : Nat) (newSlot : Slot) (xs ys : List Slot)
    (edit : insertAfter anchor newSlot xs = some ys) : xs.Sublist ys := by
  induction xs generalizing ys with
  | nil => simp [insertAfter] at edit
  | cons s xs ih =>
    by_cases h : s.id = anchor
    · have out : s :: newSlot :: xs = ys := by simpa [insertAfter, h] using edit
      rw [← out]
      exact (List.Sublist.cons newSlot (List.Sublist.refl xs)).cons₂ s
    · cases tail : insertAfter anchor newSlot xs with
      | none => simp [insertAfter, h, tail] at edit
      | some zs =>
        have out : s :: zs = ys := by simpa [insertAfter, h, tail] using edit
        rw [← out]
        exact (ih zs tail).cons₂ s

theorem insert_preserves_existing_slots (anchor : Nat) (newSlot : Slot) (xs ys : List Slot)
    (edit : insert anchor newSlot xs = some ys) : xs.Sublist ys := by
  by_cases present : newSlot.id ∈ ids xs
  · simp [insert, present] at edit
  · exact insert_after_preserves_slots anchor newSlot xs ys
      (by simpa [insert, present] using edit)

theorem deleting_new_identity_need_not_commute :
    insert 109 newSlot (markDeleted newSlot.id initial) ≠
      (insert 109 newSlot initial).map (markDeleted newSlot.id) := by decide


theorem insert_after_bind_cons (anchor : Nat) (newSlot s : Slot)
    (tail : Option (List Slot)) (different : s.id ≠ anchor) :
    (tail.map (fun xs => s :: xs)).bind (insertAfter anchor newSlot) =
      (tail.bind (insertAfter anchor newSlot)).map (fun xs => s :: xs) := by
  cases tail <;> simp [insertAfter, different]

theorem insert_after_independent_commutes (a b : Nat) (x y : Slot)
    (xs : List Slot) (different : a ≠ b) (notNewB : x.id ≠ b) (notNewA : y.id ≠ a) :
    (insertAfter a x xs).bind (insertAfter b y) =
      (insertAfter b y xs).bind (insertAfter a x) := by
  induction xs with
  | nil => rfl
  | cons s xs ih =>
    by_cases ha : s.id = a
    · cases rb : insertAfter b y xs <;> simp [insertAfter, ha, different, notNewB, rb]
    · by_cases hb : s.id = b
      · cases ra : insertAfter a x xs <;> simp [insertAfter, hb, Ne.symm different, notNewA, ra]
      · simp only [insertAfter, beq_eq_false_iff_ne.mpr ha, beq_eq_false_iff_ne.mpr hb, Bool.false_eq_true, if_false]
        rw [insert_after_bind_cons b y s _ hb, insert_after_bind_cons a x s _ ha, ih]


theorem insert_after_id_membership (anchor id : Nat) (newSlot : Slot)
    (xs ys : List Slot) (edit : insertAfter anchor newSlot xs = some ys) :
    id ∈ ids ys ↔ id = newSlot.id ∨ id ∈ ids xs :=
  (insert_after_ids_perm anchor newSlot xs ys edit).mem_iff.symm.trans List.mem_cons

theorem independent_insert_commutes (a b : Nat) (x y : Slot) (xs : List Slot)
    (different : a ≠ b) (notNewB : x.id ≠ b) (notNewA : y.id ≠ a)
    (differentNew : x.id ≠ y.id) (freshX : x.id ∉ ids xs) (freshY : y.id ∉ ids xs) :
    (insert a x xs).bind (insert b y) =
      (insert b y xs).bind (insert a x) := by
  have firstA : insert a x xs = insertAfter a x xs := by simp [insert, freshX]
  have firstB : insert b y xs = insertAfter b y xs := by simp [insert, freshY]
  rw [firstA, firstB]
  have h := insert_after_independent_commutes a b x y xs different notNewB notNewA
  cases ax : insertAfter a x xs with
  | none =>
    cases byy : insertAfter b y xs with
    | none => rfl
    | some ys =>
      have stillFresh : x.id ∉ ids ys := by
        rw [insert_after_id_membership b x.id y xs ys byy]
        simp [differentNew, freshX]
      simpa [ax, byy, insert, stillFresh] using h
  | some xxs =>
    have stillFreshY : y.id ∉ ids xxs := by
      rw [insert_after_id_membership a y.id x xs xxs ax]
      simp [Ne.symm differentNew, freshY]
    cases byy : insertAfter b y xs with
    | none => simpa [ax, byy, insert, stillFreshY] using h
    | some yys =>
      have stillFreshX : x.id ∉ ids yys := by
        rw [insert_after_id_membership b x.id y xs yys byy]
        simp [differentNew, freshX]
      simpa [ax, byy, insert, stillFreshY, stillFreshX] using h

theorem newly_inserted_anchor_order_matters :
    (insert 1100 newSlot initial).bind (insert 1101 sibling) ≠
      (insert 1101 sibling initial).bind (insert 1100 newSlot) := by decide

end AmendmentReplay
