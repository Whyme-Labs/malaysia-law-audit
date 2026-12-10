/- Independent bounded structural model. IDs are local synthetic Nat labels.
   Last-event abstraction is compared against full journals in Python. -/
namespace AmendmentInteraction

set_option maxRecDepth 8192
set_option maxHeartbeats 10000000

structure Slot where
  id : Nat
  active : Bool
  lastEvent : Nat
  deriving DecidableEq, Repr

inductive Edit where
  | insert (target anchor event : Nat)
  | delete (target event : Nat)
  | replace (target event : Nat)
  deriving Repr

def insertAt (anchor : Nat) (s : Slot) : List Slot → Option (List Slot)
  | [] => none
  | x :: xs => if x.id == anchor then some (x :: s :: xs)
    else (insertAt anchor s xs).map (fun ys => x :: ys)

def change (target event : Nat) (active : Bool) : List Slot → Option (List Slot)
  | [] => none
  | x :: xs => if x.id == target then
      if x.active then some ({ x with active := active, lastEvent := event } :: xs) else none
    else (change target event active xs).map (fun ys => x :: ys)

def step (e : Edit) (xs : List Slot) : Option (List Slot) :=
  match e with
  | .insert target anchor event =>
      if xs.any (fun s => s.id == target) then none
      else insertAt anchor {id := target, active := true, lastEvent := event} xs
  | .delete target event => change target event false xs
  | .replace target event => change target event true xs

def run2 (a b : Edit) (xs : List Slot) : Option (List Slot) :=
  (step a xs).bind (step b)

def initial (key : List (Nat × Bool)) : List Slot :=
  key.map (fun x => {id := x.1, active := x.2, lastEvent := 0})

def classifyPair (a b : Edit) (key : List (Nat × Bool)) : Nat :=
  match run2 a b (initial key), run2 b a (initial key) with
  | none, none => 0
  | some _, none => 1
  | none, some _ => 2
  | some xs, some ys => if xs == ys then 3 else 4

def insertEvery (x : Nat × Bool) : List (Nat × Bool) → List (List (Nat × Bool))
  | [] => [[x]]
  | y :: ys => (x :: y :: ys) :: (insertEvery x ys).map (fun zs => y :: zs)

def initialStates : List Nat → List (List (Nat × Bool))
  | [] => [[]]
  | x :: xs => (initialStates xs).flatMap
    (fun key => [key] ++ insertEvery (x,false) key ++ insertEvery (x,true) key)

def checkRows (a b : Edit) (rows : List (List (Nat × Bool) × Nat)) : Bool :=
  rows.all (fun r => classifyPair a b r.1 == r.2)

def coverage (ids : List Nat) (rows : List (List (Nat × Bool) × Nat)) : Bool :=
  let expected := initialStates ids
  let keys := rows.map Prod.fst
  (expected.length == keys.length) && expected.all (fun k => keys.contains k)

def tally (ids : List Nat) (a b : Edit) : List Nat :=
  let codes := (initialStates ids).map (classifyPair a b)
  [0,1,2,3,4].map (fun c => (codes.filter (fun x => x == c)).length)

end AmendmentInteraction
