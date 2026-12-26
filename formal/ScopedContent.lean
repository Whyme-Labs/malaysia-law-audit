/- Independent finite model for the Act 53 s110C(1) development example.
   Manual observed counts are inputs, not authenticated legislative text.
   Token IDs: 0=an, 1=operator, 2=a, 3=takaful, 4=other. -/
namespace ScopedContent

def hits : List Nat → Nat
  | 0 :: 1 :: xs => 1 + hits xs
  | _ :: xs => hits xs
  | [] => 0

def rewrite : List Nat → List Nat
  | 0 :: 1 :: xs => 2 :: 3 :: 1 :: xs
  | x :: xs => x :: rewrite xs
  | [] => []

def uniqueEdit (xs : List Nat) : Option (List Nat) :=
  if hits xs == 1 then some (rewrite xs) else none

def scopedEdit (target : Nat) (rows : List (List Nat)) : Option (List (List Nat)) :=
  match target, rows with
  | _, [] => none
  | 0, x :: xs => (uniqueEdit x).map (fun y => y :: xs)
  | n+1, x :: xs => (scopedEdit n xs).map (fun ys => x :: ys)

def countEdit (target : Nat) (rows : List (Nat × Nat)) : Option (List (Nat × Nat)) :=
  match target, rows with
  | _, [] => none
  | 0, (old,new) :: xs => if old == 1 then some ((0,new+1) :: xs) else none
  | n+1, x :: xs => (countEdit n xs).map (fun ys => x :: ys)

def observedBefore : List (Nat × Nat) := [(1,0),(1,0),(1,0),(0,0)]
def observed2023 : List (Nat × Nat) := [(0,1),(1,0),(1,0),(0,0)]
def observed2026 : List (Nat × Nat) := [(0,1),(1,0),(1,0),(0,0)]

theorem observed_2023 : countEdit 0 observedBefore = some observed2023 := by decide
theorem observed_2026 : countEdit 0 observedBefore = some observed2026 := by decide
theorem omission_detected : observedBefore ≠ observed2023 := by decide
theorem global_mutant_detected :
    observedBefore.map (fun p => (0,p.1+p.2)) ≠ observed2023 := by decide
theorem wrong_scope_detected : countEdit 1 observedBefore ≠ some observed2023 := by decide
theorem replay_rejected : countEdit 0 observed2023 = none := by decide

theorem preserves_siblings (x : List Nat) (xs : List (List Nat)) :
    scopedEdit 0 (x :: xs) = (uniqueEdit x).map (fun y => y :: xs) := rfl

theorem exact_tokens :
    scopedEdit 0 [[4,0,1,4],[0,1],[0,1],[]] =
      some [[4,2,3,1,4],[0,1],[0,1],[]] := by decide
theorem repeated_anchor : uniqueEdit [0,1,0,1] = none := by decide
theorem missing_anchor : uniqueEdit [0,4,1] = none := by decide
theorem scope_boundary : scopedEdit 0 [[0],[1]] = none := by decide
theorem missing_scope : scopedEdit 2 [[0,1]] = none := by decide
theorem repeat_tokens : uniqueEdit [2,3,1] = none := by decide

end ScopedContent

/- Unbounded fixed-pattern count-delta theorem. Unlike hits above,
   countStarts tests every distinct start, as the Python occurrence counter does.
   IDs remain exact-token classes; arbitrary Nat IDs are allowed. -/
namespace ScopedContent

def oldStarts : List Nat → Bool
  | a :: b :: _ => a == 0 && b == 1
  | _ => false

def newStarts : List Nat → Bool
  | a :: b :: c :: _ => a == 2 && b == 3 && c == 1
  | _ => false

def countStarts (starts : List Nat → Bool) : List Nat → Nat
  | [] => 0
  | x :: xs => (if starts (x :: xs) then 1 else 0) + countStarts starts xs

theorem old_start_preserved (x : Nat) (left right : List Nat) :
    oldStarts (x :: (left ++ [0,1] ++ right)) =
      oldStarts (x :: (left ++ [2,3,1] ++ right)) := by
  cases left <;> simp [oldStarts]

theorem new_start_preserved (x : Nat) (left right : List Nat) :
    newStarts (x :: (left ++ [0,1] ++ right)) =
      newStarts (x :: (left ++ [2,3,1] ++ right)) := by
  cases left with
  | nil => simp [newStarts]
  | cons y ys =>
    cases ys <;> simp [newStarts]

theorem old_count_replacement (left right : List Nat) :
    countStarts oldStarts (left ++ [0,1] ++ right) =
      countStarts oldStarts (left ++ [2,3,1] ++ right) + 1 := by
  induction left with
  | nil =>
    cases right <;> simp [countStarts, oldStarts, Nat.add_comm]
  | cons x xs ih =>
    simp only [List.cons_append, countStarts]
    rw [old_start_preserved, ih]
    rw [Nat.add_assoc]

theorem new_count_replacement (left right : List Nat) :
    countStarts newStarts (left ++ [2,3,1] ++ right) =
      countStarts newStarts (left ++ [0,1] ++ right) + 1 := by
  induction left with
  | nil =>
    cases right with
    | nil => decide
    | cons r rs => cases rs <;> simp [countStarts, newStarts, Nat.add_comm]
  | cons x xs ih =>
    simp only [List.cons_append, countStarts]
    rw [← new_start_preserved, ih]
    rw [Nat.add_assoc]

theorem unique_anchor_count_projection (left right : List Nat)
    (unique : countStarts oldStarts (left ++ [0,1] ++ right) = 1) :
    (countStarts oldStarts (left ++ [2,3,1] ++ right),
      countStarts newStarts (left ++ [2,3,1] ++ right)) =
    (0, countStarts newStarts (left ++ [0,1] ++ right) + 1) := by
  have h := old_count_replacement left right
  rw [unique] at h
  have zero : countStarts oldStarts (left ++ [2,3,1] ++ right) = 0 := by
    exact Nat.add_right_cancel (m := 1) h.symm
  rw [zero, new_count_replacement]


theorem old_starts_nonzero (x : Nat) (xs : List Nat) (h : x ≠ 0) :
    oldStarts (x :: xs) = false := by
  cases xs <;> simp [oldStarts, h]

theorem hits_eq_count (xs : List Nat) : hits xs = countStarts oldStarts xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    cases x with
    | succ x =>
      cases xs <;> simp [hits, countStarts, oldStarts, ih]
    | zero =>
      cases xs with
      | nil => rfl
      | cons y ys =>
        cases y with
        | zero => simp [hits, countStarts, oldStarts, ih]
        | succ y =>
          cases y with
          | succ y => simp [hits, countStarts, oldStarts, ih]
          | zero =>
            have hc : hits ys = countStarts oldStarts ys := by
              simpa [hits, countStarts, old_starts_nonzero] using ih
            cases ys <;> simp [hits, countStarts, oldStarts, hc]


theorem rewrite_nonmatch (x : Nat) (xs : List Nat)
    (noStart : oldStarts (x :: xs) = false) :
    rewrite (x :: xs) = x :: rewrite xs := by
  cases x with
  | succ x => cases xs <;> rfl
  | zero =>
    cases xs with
    | nil => rfl
    | cons y ys =>
      cases y with
      | zero => rfl
      | succ y =>
        cases y with
        | zero => simp [oldStarts] at noStart
        | succ y => rfl

theorem rewrite_split (xs : List Nat) (someHit : hits xs > 0) :
    ∃ left right : List Nat, xs = left ++ [0,1] ++ right ∧
      rewrite xs = left ++ [2,3,1] ++ right := by
  induction xs with
  | nil => simp [hits] at someHit
  | cons x xs ih =>
    by_cases head : oldStarts (x :: xs) = true
    · cases xs with
      | nil => simp [oldStarts] at head
      | cons y ys =>
        simp [oldStarts] at head
        obtain ⟨rfl, rfl⟩ := head
        exact ⟨[], ys, rfl, rfl⟩
    · have noStart : oldStarts (x :: xs) = false := by
        cases h : oldStarts (x :: xs) <;> simp_all
      have tailHit : hits xs > 0 := by
        rw [hits_eq_count] at someHit ⊢
        simpa [countStarts, noStart] using someHit
      obtain ⟨left, right, hl, hr⟩ := ih tailHit
      exact ⟨x :: left, right, by simp [hl], by simp [rewrite_nonmatch x xs noStart, hr]⟩

def countRow (xs : List Nat) : Nat × Nat :=
  (countStarts oldStarts xs, countStarts newStarts xs)

theorem unique_edit_projection (xs : List Nat) :
    (uniqueEdit xs).map countRow =
      if (countRow xs).1 == 1 then some (0, (countRow xs).2 + 1) else none := by
  by_cases h : hits xs = 1
  · have hit : hits xs > 0 := by rw [h]; decide
    obtain ⟨left, right, hl, hr⟩ := rewrite_split xs hit
    have count : countStarts oldStarts xs = 1 := by rw [← hits_eq_count, h]
    have first : (countRow xs).1 = 1 := count
    have projected : countRow (rewrite xs) = (0, (countRow xs).2 + 1) := by
      rw [hr]
      conv => rhs; rw [hl]
      exact unique_anchor_count_projection left right (by rw [← hl]; exact count)
    simp [uniqueEdit, h, first, projected]
  · have notFirst : (countRow xs).1 ≠ 1 := by
      simpa [countRow, ← hits_eq_count] using h
    simp [uniqueEdit, h, notFirst]


theorem scoped_count_projection (target : Nat) (rows : List (List Nat)) :
    (scopedEdit target rows).map (List.map countRow) =
      countEdit target (rows.map countRow) := by
  induction rows generalizing target with
  | nil => cases target <;> rfl
  | cons x xs ih =>
    cases target with
    | zero =>
      have row := unique_edit_projection x
      cases hc : countRow x with
      | mk old new =>
        cases hu : uniqueEdit x <;> by_cases h : old = 1 <;>
          simp_all [scopedEdit, countEdit]
    | succ n =>
      have step := ih n
      cases result : scopedEdit n xs <;> simp [scopedEdit, countEdit, result] at step ⊢
      all_goals rw [← step] <;> rfl

end ScopedContent
