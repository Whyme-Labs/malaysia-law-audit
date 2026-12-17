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
