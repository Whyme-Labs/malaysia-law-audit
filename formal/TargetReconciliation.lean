/- Independent finite abstraction of literal observations. Neither a proof of
   parser correctness nor a legal conclusion; all observations are review-only. -/
namespace TargetReconciliation

inductive EditKind where
  | insert
  | replace
  | delete
  | renumber
  deriving DecidableEq, Repr

inductive Observed where
  | unobserved
  | deleted
  | live (fingerprint : Nat)
  deriving DecidableEq, Repr

inductive Outcome where
  | labelUnobserved
  | deletedMarkerObserved
  | stillObserved
  | targetDeleted
  | renumberUnverified
  | payloadUnverified
  | fingerprintEqual
  | fingerprintDifferent
  deriving DecidableEq, Repr

def classify (kind : EditKind) (expected : Option Nat) (actual : Observed) : Outcome :=
  match actual with
  | .unobserved => .labelUnobserved
  | .deleted =>
    if kind == .delete then .deletedMarkerObserved
    else if kind == .renumber then .renumberUnverified else .targetDeleted
  | .live h =>
    if kind == .delete then .stillObserved
    else if kind == .renumber then .renumberUnverified
    else match expected with
      | none => .payloadUnverified
      | some e => if e == h then .fingerprintEqual else .fingerprintDifferent

def isLegalPromotion (_ : Outcome) : Bool := false

theorem never_promote (k : EditKind) (e : Option Nat) (a : Observed) :
    isLegalPromotion (classify k e a) = false := rfl

theorem absence_not_deletion (e : Option Nat) :
    classify .delete e .unobserved = .labelUnobserved := rfl

theorem explicit_deleted_marker :
    classify .delete none .deleted = .deletedMarkerObserved := by decide

theorem retained_label :
    classify .delete none (.live 1) = .stillObserved := by decide

theorem equal_literal_projection :
    classify .insert (some 42) (.live 42) = .fingerprintEqual := by decide

theorem differing_literal_projection :
    classify .replace (some 42) (.live 43) = .fingerprintDifferent := by decide

theorem unknown_payload_not_equal :
    classify .replace none (.live 42) = .payloadUnverified := by decide

inductive DateRelation where
  | unknown
  | targetEarlier
  | targetNotEarlier
  deriving DecidableEq, Repr

def compareMetadata (amendment target : Option Nat) : DateRelation :=
  match amendment, target with
  | some a, some t => if t < a then .targetEarlier else .targetNotEarlier
  | _, _ => .unknown

theorem older_osha_snapshot :
    compareMetadata (some 20240601) (some 20060101) = .targetEarlier := by decide

theorem pdpa_snapshot_metadata :
    compareMetadata (some 20241224) (some 20250601) = .targetNotEarlier := by decide

theorem missing_metadata_unknown (d : Option Nat) :
    compareMetadata none d = .unknown := by cases d <;> rfl

def bindingAllowed (declarations : List Nat) (exactTitle uniqueTarget shortTitle : Bool) : Bool :=
  declarations.length == 1 && exactTitle && uniqueTarget && shortTitle

theorem no_declaration_no_binding (a b c : Bool) :
    bindingAllowed [] a b c = false := by cases a <;> cases b <;> cases c <;> decide

theorem ambiguous_declaration_no_binding (a b : Nat) :
    bindingAllowed [a,b] true true true = false := by decide

theorem wrong_title_no_binding :
    bindingAllowed [514] false true true = false := by decide

theorem unique_explicit_binding :
    bindingAllowed [514] true true true = true := by decide

end TargetReconciliation
