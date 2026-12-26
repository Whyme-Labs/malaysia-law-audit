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

/- Exact output and refusal characterization for the existing scoped model.
   This is a token-list result, not a proof about unparsed legal text. -/
namespace ScopedContent

theorem rewrite_at_unique_split (left right : List Nat)
    (one : countStarts oldStarts (left ++ [0,1] ++ right) = 1) :
    rewrite (left ++ [0,1] ++ right) = left ++ [2,3,1] ++ right := by
  induction left with
  | nil => rfl
  | cons x xs ih =>
    have delta := old_count_replacement xs right
    have noStart : oldStarts (x :: (xs ++ [0,1] ++ right)) = false := by
      by_cases head : oldStarts (x :: (xs ++ [0,1] ++ right)) = true
      · simp only [List.cons_append, countStarts, head, if_true] at one
        omega
      · cases h : oldStarts (x :: (xs ++ [0,1] ++ right)) <;> simp_all
    have oneTail : countStarts oldStarts (xs ++ [0,1] ++ right) = 1 := by
      simpa only [List.cons_append, countStarts, noStart, Bool.false_eq_true,
        if_false, Nat.zero_add] using one
    simp only [List.cons_append]
    rw [rewrite_nonmatch x (xs ++ [0,1] ++ right) noStart, ih oneTail]

theorem unique_edit_exact (row revised : List Nat) :
    uniqueEdit row = some revised ↔
      ∃ left right : List Nat,
        row = left ++ [0,1] ++ right ∧
        countStarts oldStarts row = 1 ∧
        revised = left ++ [2,3,1] ++ right := by
  constructor
  · intro edited
    by_cases h : hits row = 1
    · have hit : hits row > 0 := by rw [h]; decide
      obtain ⟨left, right, hl, hr⟩ := rewrite_split row hit
      have out : rewrite row = revised := by simpa [uniqueEdit, h] using edited
      exact ⟨left, right, hl, by rw [← hits_eq_count, h], out.symm.trans hr⟩
    · simp [uniqueEdit, h] at edited
  · rintro ⟨left, right, hl, one, hr⟩
    have count : hits row = 1 := by rw [hits_eq_count, one]
    have edit := rewrite_at_unique_split left right (by rw [← hl]; exact one)
    have result : rewrite row = revised := by rw [hl, edit, hr]
    simp [uniqueEdit, count, result]


theorem scoped_edit_shape (target : Nat) (rows output : List (List Nat)) :
    scopedEdit target rows = some output ↔
      ∃ before after : List (List Nat), ∃ row revised : List Nat,
        before.length = target ∧ rows = before ++ row :: after ∧
        uniqueEdit row = some revised ∧ output = before ++ revised :: after := by
  induction rows generalizing target output with
  | nil =>
    constructor
    · intro h; cases target <;> simp [scopedEdit] at h
    · rintro ⟨before, after, row, revised, _, hRows, _, _⟩
      cases before <;> simp at hRows
  | cons x xs ih =>
    cases target with
    | zero =>
      constructor
      · intro h
        cases edit : uniqueEdit x with
        | none => simp [scopedEdit, edit] at h
        | some revised =>
          have out : revised :: xs = output := by simpa [scopedEdit, edit] using h
          exact ⟨[], xs, x, revised, rfl, rfl, edit, out.symm⟩
      · rintro ⟨before, after, row, revised, hlen, hRows, edit, hout⟩
        cases before with
        | nil =>
          simp only [List.nil_append, List.cons.injEq] at hRows
          obtain ⟨rfl, rfl⟩ := hRows
          simp [scopedEdit, edit, hout]
        | cons h t => simp at hlen
    | succ n =>
      constructor
      · intro h
        cases edit : scopedEdit n xs with
        | none => simp [scopedEdit, edit] at h
        | some ys =>
          have out : x :: ys = output := by simpa [scopedEdit, edit] using h
          obtain ⟨before, after, row, revised, hlen, hRows, hEdit, hOut⟩ :=
            (ih n ys).mp edit
          exact ⟨x :: before, after, row, revised, by simp [hlen], by simp [hRows],
            hEdit, by rw [← out]; simp [hOut]⟩
      · rintro ⟨before, after, row, revised, hlen, hRows, hEdit, hOut⟩
        cases before with
        | nil => simp at hlen
        | cons head rest =>
          simp at hlen
          simp only [List.cons_append, List.cons.injEq] at hRows
          obtain ⟨rfl, hRows⟩ := hRows
          have edit := (ih n (rest ++ revised :: after)).mpr
            ⟨rest, after, row, revised, hlen, hRows, hEdit, rfl⟩
          simp [scopedEdit, edit, hOut]

theorem scoped_edit_exact (target : Nat) (rows output : List (List Nat)) :
    scopedEdit target rows = some output ↔
      ∃ before after : List (List Nat), ∃ left right : List Nat,
        before.length = target ∧
        rows = before ++ (left ++ [0,1] ++ right) :: after ∧
        countStarts oldStarts (left ++ [0,1] ++ right) = 1 ∧
        output = before ++ (left ++ [2,3,1] ++ right) :: after := by
  rw [scoped_edit_shape]
  constructor
  · rintro ⟨before, after, row, revised, hlen, hRows, hEdit, hOut⟩
    obtain ⟨left, right, hl, one, hr⟩ := (unique_edit_exact row revised).mp hEdit
    exact ⟨before, after, left, right, hlen, by rw [hRows, hl],
      by rw [← hl]; exact one, by rw [hOut, hr]⟩
  · rintro ⟨before, after, left, right, hlen, hRows, one, hOut⟩
    exact ⟨before, after, left ++ [0,1] ++ right, left ++ [2,3,1] ++ right,
      hlen, hRows, (unique_edit_exact _ _).mpr ⟨left, right, rfl, one, rfl⟩, hOut⟩

theorem scoped_edit_reject_iff (target : Nat) (rows : List (List Nat)) :
    scopedEdit target rows = none ↔
      match rows[target]? with
      | none => True
      | some row => countStarts oldStarts row ≠ 1 := by
  induction rows generalizing target with
  | nil => cases target <;> simp [scopedEdit]
  | cons x xs ih =>
    cases target with
    | zero =>
      simp [scopedEdit, uniqueEdit, hits_eq_count]
    | succ n =>
      simp [scopedEdit, ih]


theorem scoped_edit_length (target : Nat) (rows output : List (List Nat))
    (edit : scopedEdit target rows = some output) :
    output.length = rows.length := by
  obtain ⟨before, after, row, revised, _, hRows, _, hOut⟩ :=
    (scoped_edit_shape target rows output).mp edit
  simp [hRows, hOut]

theorem scoped_edit_other_row (target i : Nat) (rows output : List (List Nat))
    (edit : scopedEdit target rows = some output) (outside : i ≠ target) :
    output[i]? = rows[i]? := by
  induction rows generalizing target i output with
  | nil => cases target <;> simp [scopedEdit] at edit
  | cons x xs ih =>
    cases target with
    | zero =>
      cases h : uniqueEdit x with
      | none => simp [scopedEdit, h] at edit
      | some revised =>
        have out : revised :: xs = output := by simpa [scopedEdit, h] using edit
        rw [← out]
        cases i with
        | zero => exact False.elim (outside rfl)
        | succ i => simp
    | succ n =>
      cases h : scopedEdit n xs with
      | none => simp [scopedEdit, h] at edit
      | some ys =>
        have out : x :: ys = output := by simpa [scopedEdit, h] using edit
        rw [← out]
        cases i with
        | zero => simp
        | succ i =>
          simp only [List.getElem?_cons_succ]
          exact ih n i ys h (by simpa using outside)


/- These two wrong complete outputs satisfy the earlier count-only
   projection at every index. The actual scoped edit does not return them. -/
theorem count_blind_wrong_sibling :
    (scopedEdit 0 [[0,1],[99]]).map (List.map countRow) =
      some ([[2,3,1],[100]].map countRow) ∧
    scopedEdit 0 [[0,1],[99]] ≠ some [[2,3,1],[100]] := by decide

theorem count_blind_sibling_swap :
    (scopedEdit 1 [[99],[0,1],[100]]).map (List.map countRow) =
      some ([[100],[2,3,1],[99]].map countRow) ∧
    scopedEdit 1 [[99],[0,1],[100]] ≠ some [[100],[2,3,1],[99]] := by decide

end ScopedContent
