/- Typed literal commencement comparison. This abstraction is not a legal
   chronology, nor a proof of equivalence to the Python lexical parser. -/
namespace CommencementEvidence

inductive Axis where
  | calendar
  | assessmentYear
  | financialYearStart
  | actCommencement
  deriving DecidableEq, Repr

structure Label where
  axis : Axis
  start : Option Nat
  deriving DecidableEq, Repr

inductive Relation where
  | scopeUnaligned
  | unresolved
  | incomparable
  | relativeEvent
  | earlier
  | same
  | later
  deriving DecidableEq, Repr

def relation (aligned : Bool) (a b : Option Label) : Relation :=
  if !aligned then .scopeUnaligned else
  match a, b with
  | some x, some y =>
    if x.axis != y.axis then .incomparable else
    match x.start, y.start with
    | some m, some n => if m < n then .earlier else if m = n then .same else .later
    | _, _ => .relativeEvent
  | _, _ => .unresolved

theorem misaligned_scope_never_ordered (a b : Option Label) :
    relation false a b = .scopeUnaligned := by rfl

theorem different_axes_never_ordered (a b : Label) (h : a.axis ≠ b.axis) :
    relation true (some a) (some b) = .incomparable := by
  simp [relation, h]

theorem absent_label_unresolved (b : Option Label) :
    relation true none b = .unresolved := by
  cases b <;> rfl

def ya (y : Nat) : Label := { axis := .assessmentYear, start := some y }
def day (n : Nat) : Label := { axis := .calendar, start := some n }
def financial (n : Nat) : Label := { axis := .financialYearStart, start := some n }
def event : Label := { axis := .actCommencement, start := none }

theorem assessment_2005_not_calendar_2005 :
    relation true (some (ya 2005)) (some (day 20050101)) = .incomparable := by decide

theorem financial_start_not_calendar :
    relation true (some (financial 20250101)) (some (day 20250101)) = .incomparable := by decide

theorem unresolved_act_event_not_equal_date :
    relation true (some event) (some event) = .relativeEvent := by decide

-- Literal source-derived labels only: not legal effective dates or precedence.
theorem act639_equal_assessment_start :
    relation true (some (ya 2005)) (some (ya 2005)) = .same := by decide

theorem act683_equal_assessment_start :
    relation true (some (ya 2008)) (some (ya 2008)) = .same := by decide

theorem calendar_order :
    relation true (some (day 20240101)) (some (day 20250101)) = .earlier := by decide

theorem calendar_reverse_order :
    relation true (some (day 20250101)) (some (day 20240101)) = .later := by decide

theorem different_instruments_defer_even_equal_labels :
    relation false (some (ya 2005)) (some (ya 2005)) = .scopeUnaligned := by decide

end CommencementEvidence
