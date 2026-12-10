namespace NestedAmendmentImpact

structure Slot where
  identity : Nat
  label : Nat
  active : Bool
  deriving DecidableEq, Repr

inductive Edit where
  | insert (anchor : Nat) (labels : List Nat)
  | delete (target : Nat)
  | replace (target : Nat)
  | renumber (target destination : Nat)
  deriving Repr

def hasLabel (s : List Slot) (n : Nat) : Bool :=
  s.any (fun x => x.label == n)

def activeLabel (s : List Slot) (n : Nat) : Bool :=
  s.any (fun x => x.label == n && x.active)

def distinct : List Nat → Bool
  | [] => true
  | x :: xs => !(xs.contains x) && distinct xs

def after (anchor : Nat) (items : List Slot) : List Slot → List Slot
  | [] => []
  | x :: xs => if x.label == anchor then x :: (items ++ xs) else x :: after anchor items xs

def applyEdit (s : List Slot) (e : Edit) : Option (List Slot) :=
  match e with
  | .insert anchor labels =>
    if hasLabel s anchor && distinct labels && !labels.isEmpty &&
       labels.all (fun n => !(hasLabel s n)) then
      some (after anchor (labels.map (fun n => ⟨n + 10, n, true⟩)) s)
    else none
  | .delete t =>
    if activeLabel s t then some (s.map (fun x => if x.label == t then {x with active := false} else x))
    else none
  | .replace t => if activeLabel s t then some s else none
  | .renumber t d =>
    if activeLabel s t && !(hasLabel s d) then
      some (s.map (fun x => if x.label == t then {x with label := d} else x))
    else none

def initial : List Slot := [⟨1,1,true⟩,⟨2,2,false⟩,⟨3,3,true⟩]

theorem inserted_block_order :
    applyEdit initial (.insert 1 [4,5]) =
      some [⟨1,1,true⟩,⟨14,4,true⟩,⟨15,5,true⟩,⟨2,2,false⟩,⟨3,3,true⟩] := by decide

theorem tombstone_reserves_label : applyEdit initial (.insert 1 [2]) = none := by decide
theorem no_partial_insert : applyEdit initial (.insert 1 [4,2]) = none := by decide
theorem no_duplicate_insert : applyEdit initial (.insert 1 [4,4]) = none := by decide
theorem deletion_keeps_identity :
    applyEdit initial (.delete 1) = some [⟨1,1,false⟩,⟨2,2,false⟩,⟨3,3,true⟩] := by decide
theorem rename_keeps_identity :
    applyEdit initial (.renumber 1 4) = some [⟨1,4,true⟩,⟨2,2,false⟩,⟨3,3,true⟩] := by decide
theorem rename_rejects_tombstone_destination : applyEdit initial (.renumber 1 2) = none := by decide
theorem inactive_cannot_rename : applyEdit initial (.renumber 2 4) = none := by decide
theorem inactive_cannot_replace : applyEdit initial (.replace 2) = none := by decide

def insertEvery (x : Slot) : List Slot → List (List Slot)
  | [] => [[x]]
  | y :: ys => (x :: y :: ys) :: (insertEvery x ys).map (fun zs => y :: zs)

def states : List Nat → List (List Slot)
  | [] => [[]]
  | n :: ns =>
    (states ns).flatMap (fun s =>
      [s] ++ insertEvery ⟨n,n,false⟩ s ++ insertEvery ⟨n,n,true⟩ s)

def edits : List Edit :=
  [1,2,3].flatMap (fun t =>
    [.delete t,.replace t] ++
    ([1,2,3].filter (fun d => d != t)).flatMap (fun d => [.insert t [d], .renumber t d]) ++
    [.insert t ([1,2,3].filter (fun d => d != t))])

def results : List Bool :=
  (states [1,2,3]).flatMap (fun s => edits.map (fun e => (applyEdit s e).isSome))

set_option maxRecDepth 100000 in
set_option maxHeartbeats 50000000 in
theorem finite_totals :
  (states [1,2,3]).length = 79 ∧ edits.length = 21 ∧ results.length = 1659 ∧
  (results.filter id).length = 294 ∧ (results.filter (! ·)).length = 1365 := by decide

structure Scope where
  act : Nat
  sectionId : Nat
  path : List Nat
  deriving DecidableEq, Repr

def pathPrefix : List Nat → List Nat → Bool
  | [], _ => true
  | _ :: _, [] => false
  | x :: xs, y :: ys => x == y && pathPrefix xs ys

def overlap (a b : Scope) : Bool :=
  a.act == b.act && a.sectionId == b.sectionId && (pathPrefix a.path b.path || pathPrefix b.path a.path)

theorem whole_section_overlaps_subsection : overlap ⟨53,44,[]⟩ ⟨53,44,[6,2]⟩ = true := by decide
theorem sibling_not_overlap : overlap ⟨53,44,[6,1]⟩ ⟨53,44,[6,2]⟩ = false := by decide
theorem act_boundary_not_overlap : overlap ⟨53,44,[6]⟩ ⟨378,44,[6]⟩ = false := by decide
theorem section_boundary_not_overlap : overlap ⟨53,44,[6]⟩ ⟨53,45,[6]⟩ = false := by decide

-- Literal commencement partitions, not a determination of operative law.
def uncovered (excluded specified : List Nat) : List Nat :=
  excluded.filter (fun n => !(specified.contains n))
def unexpected (excluded specified : List Nat) : List Nat :=
  specified.filter (fun n => !(excluded.contains n))

theorem partition_concordance :
    uncovered [2,3] [3,2] = [] ∧ unexpected [2,3] [3,2] = [] := by decide
theorem partition_mismatch :
    uncovered [10,22] [2,10] = [22] ∧ unexpected [10,22] [2,10] = [2] := by decide

end NestedAmendmentImpact
