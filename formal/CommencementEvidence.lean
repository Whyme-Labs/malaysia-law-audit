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

/- General literal-start comparison laws. Scope alignment is supplied by
   the caller for each comparison; it is not inferred from temporal labels. -/
namespace CommencementEvidence

def reverseRelation : Relation → Relation
  | .earlier => .later
  | .later => .earlier
  | r => r

theorem relation_reverse (aligned : Bool) (a b : Option Label) :
    reverseRelation (relation aligned a b) = relation aligned b a := by
  cases aligned with
  | false => rfl
  | true =>
    cases a with
    | none => cases b <;> rfl
    | some a =>
      cases b with
      | none => rfl
      | some b =>
        by_cases eq : a.axis = b.axis
        · cases ha : a.start <;> cases hb : b.start <;>
            simp [relation, eq, ha, hb, reverseRelation]
          all_goals
            rename_i m n
            by_cases hlt : m < n
            · have hgt : ¬n < m := by omega
              have hne : n ≠ m := by omega
              simp [hlt, hgt, hne]
            · by_cases heq : m = n
              · subst n; simp
              · have hgt : n < m := by omega
                simp [hlt, heq, hgt]
        · simp [relation, eq, Ne.symm eq, reverseRelation]

theorem earlier_label_iff (a b : Label) :
    relation true (some a) (some b) = .earlier ↔
      a.axis = b.axis ∧ ∃ m n : Nat, a.start = some m ∧ b.start = some n ∧ m < n := by
  by_cases eq : a.axis = b.axis
  · cases ha : a.start <;> cases hb : b.start <;> simp [relation, eq, ha, hb]
    all_goals
      rename_i m n
      by_cases lt : m < n
      · have nle : ¬ n ≤ m := by omega
        simp [lt, nle]
      · by_cases same : m = n <;> simp [lt, same]
  · simp [relation, eq]

theorem same_label_iff (a b : Label) :
    relation true (some a) (some b) = .same ↔
      a.axis = b.axis ∧ ∃ m n : Nat, a.start = some m ∧ b.start = some n ∧ m = n := by
  by_cases eq : a.axis = b.axis
  · cases ha : a.start <;> cases hb : b.start <;> simp [relation, eq, ha, hb]
    all_goals
      rename_i m n
      by_cases same : m = n
      · subst n; simp
      · by_cases lt : m < n <;> simp [lt, same]
  · simp [relation, eq]

theorem later_label_iff (a b : Label) :
    relation true (some a) (some b) = .later ↔
      a.axis = b.axis ∧ ∃ m n : Nat, a.start = some m ∧ b.start = some n ∧ n < m := by
  by_cases eq : a.axis = b.axis
  · cases ha : a.start <;> cases hb : b.start <;> simp [relation, eq, ha, hb]
    all_goals
      rename_i m n
      by_cases e : m < n
      · have h : ¬n < m := by omega
        simp [e, h]
      · by_cases s : m = n
        · subst n; simp
        · have h : n < m := by omega
          simp [e, s, h]
  · simp [relation, eq]


def beforeOrSame (r : Relation) : Prop := r = .earlier ∨ r = .same

theorem start_le_label_iff (a b : Label) :
    beforeOrSame (relation true (some a) (some b)) ↔
      a.axis = b.axis ∧ ∃ m n : Nat, a.start = some m ∧ b.start = some n ∧ m ≤ n := by
  rw [beforeOrSame, earlier_label_iff, same_label_iff]
  constructor
  · rintro (⟨eq, m, n, hm, hn, hlt⟩ | ⟨eq, m, n, hm, hn, heq⟩)
    · exact ⟨eq, m, n, hm, hn, Nat.le_of_lt hlt⟩
    · exact ⟨eq, m, n, hm, hn, by omega⟩
  · rintro ⟨eq, m, n, hm, hn, le⟩
    by_cases hlt : m < n
    · exact Or.inl ⟨eq, m, n, hm, hn, hlt⟩
    · exact Or.inr ⟨eq, m, n, hm, hn, by omega⟩

theorem relation_le_iff (aligned : Bool) (a b : Option Label) :
    beforeOrSame (relation aligned a b) ↔
      aligned = true ∧ ∃ x y : Label, ∃ m n : Nat,
        a = some x ∧ b = some y ∧ x.axis = y.axis ∧
        x.start = some m ∧ y.start = some n ∧ m ≤ n := by
  cases aligned with
  | false => simp [beforeOrSame, relation]
  | true =>
    cases a with
    | none => cases b <;> simp [beforeOrSame, relation]
    | some a =>
      cases b with
      | none => simp [beforeOrSame, relation]
      | some b => simp [start_le_label_iff]

theorem relation_lt_iff (aligned : Bool) (a b : Option Label) :
    relation aligned a b = .earlier ↔
      aligned = true ∧ ∃ x y : Label, ∃ m n : Nat,
        a = some x ∧ b = some y ∧ x.axis = y.axis ∧
        x.start = some m ∧ y.start = some n ∧ m < n := by
  cases aligned with
  | false => simp [relation]
  | true =>
    cases a with
    | none => cases b <;> simp [relation]
    | some a =>
      cases b with
      | none => simp [relation]
      | some b => simp [earlier_label_iff]

/- Exact synthetic scope keys, corresponding to equality comparisons only.
   These are not legal scope identities, jurisdiction or source evidence. -/
structure ScopedLabel where
  principal : Nat
  instrument : Nat
  label : Option Label
  deriving DecidableEq, Repr

def scopedRelation (a b : ScopedLabel) : Relation :=
  relation (a.principal == b.principal && a.instrument == b.instrument) a.label b.label

theorem scoped_le_iff (a b : ScopedLabel) :
    beforeOrSame (scopedRelation a b) ↔
      a.principal = b.principal ∧ a.instrument = b.instrument ∧
      ∃ x y : Label, ∃ m n : Nat,
        a.label = some x ∧ b.label = some y ∧ x.axis = y.axis ∧
        x.start = some m ∧ y.start = some n ∧ m ≤ n := by
  simp [scopedRelation, relation_le_iff, and_assoc]

theorem scoped_lt_iff (a b : ScopedLabel) :
    scopedRelation a b = .earlier ↔
      a.principal = b.principal ∧ a.instrument = b.instrument ∧
      ∃ x y : Label, ∃ m n : Nat,
        a.label = some x ∧ b.label = some y ∧ x.axis = y.axis ∧
        x.start = some m ∧ y.start = some n ∧ m < n := by
  simp [scopedRelation, relation_lt_iff, and_assoc]

theorem scoped_le_transitive (a b c : ScopedLabel)
    (ab : beforeOrSame (scopedRelation a b))
    (bc : beforeOrSame (scopedRelation b c)) :
    beforeOrSame (scopedRelation a c) := by
  obtain ⟨ap, ai, x, y, m, n, hx, hy, ax, hm, hn, le₁⟩ := (scoped_le_iff a b).mp ab
  obtain ⟨bp, bi, z, w, p, q, hz, hw, bx, hp, hq, le₂⟩ := (scoped_le_iff b c).mp bc
  have yz : y = z := Option.some.inj (hy.symm.trans hz)
  subst z
  have np : n = p := Option.some.inj (hn.symm.trans hp)
  subst p
  exact (scoped_le_iff a c).mpr
    ⟨ap.trans bp, ai.trans bi, x, w, m, q, hx, hw, ax.trans bx, hm, hq, by omega⟩

theorem scoped_strict_transitive (a b c : ScopedLabel)
    (ab : beforeOrSame (scopedRelation a b))
    (bc : beforeOrSame (scopedRelation b c))
    (strict : scopedRelation a b = .earlier ∨ scopedRelation b c = .earlier) :
    scopedRelation a c = .earlier := by
  obtain ⟨ap, ai, x, y, m, n, hx, hy, ax, hm, hn, le₁⟩ := (scoped_le_iff a b).mp ab
  obtain ⟨bp, bi, z, w, p, q, hz, hw, bx, hp, hq, le₂⟩ := (scoped_le_iff b c).mp bc
  have yz : y = z := Option.some.inj (hy.symm.trans hz)
  subst z
  have np : n = p := Option.some.inj (hn.symm.trans hp)
  subst p
  have mltq : m < q := by
    rcases strict with h | h
    · obtain ⟨_, _, xx, yy, mm, nn, hxx, hyy, _, hmm, hnn, lt⟩ := (scoped_lt_iff a b).mp h
      have ex : x = xx := Option.some.inj (hx.symm.trans hxx)
      have ey : y = yy := Option.some.inj (hy.symm.trans hyy)
      subst xx; subst yy
      have em : m = mm := Option.some.inj (hm.symm.trans hmm)
      have en : n = nn := Option.some.inj (hn.symm.trans hnn)
      omega
    · obtain ⟨_, _, yy, ww, nn, qq, hyy, hww, _, hnn, hqq, lt⟩ := (scoped_lt_iff b c).mp h
      have ey : y = yy := Option.some.inj (hy.symm.trans hyy)
      have ew : w = ww := Option.some.inj (hw.symm.trans hww)
      subst yy; subst ww
      have en : n = nn := Option.some.inj (hn.symm.trans hnn)
      have eq : q = qq := Option.some.inj (hq.symm.trans hqq)
      omega
  exact (scoped_lt_iff a c).mpr
    ⟨ap.trans bp, ai.trans bi, x, w, m, q, hx, hw, ax.trans bx, hm, hq, mltq⟩


def scopedChain : List ScopedLabel → Prop
  | a :: b :: tail => beforeOrSame (scopedRelation a b) ∧ scopedChain (b :: tail)
  | _ => True

def strictEdge : List ScopedLabel → Prop
  | a :: b :: tail => scopedRelation a b = .earlier ∨ strictEdge (b :: tail)
  | _ => False

theorem scoped_chain_pairwise (xs : List ScopedLabel) :
    scopedChain xs ↔ xs.Pairwise (fun a b => beforeOrSame (scopedRelation a b)) := by
  induction xs with
  | nil => simp [scopedChain]
  | cons a rest ih =>
    cases rest with
    | nil => simp [scopedChain]
    | cons b tail =>
      change (beforeOrSame (scopedRelation a b) ∧ scopedChain (b :: tail)) ↔ _
      rw [ih]
      constructor
      · rintro ⟨ab, htail⟩
        apply List.pairwise_cons.mpr
        refine ⟨?_, htail⟩
        intro c hmem
        rcases List.mem_cons.mp hmem with h | h
        · subst c; exact ab
        · exact scoped_le_transitive a b c ab ((List.pairwise_cons.mp htail).1 c h)
      · intro pair
        obtain ⟨h, htail⟩ := List.pairwise_cons.mp pair
        exact ⟨h b (by simp), htail⟩

theorem scoped_chain_endpoint (a b : ScopedLabel) (middle : List ScopedLabel)
    (chain : scopedChain (a :: (middle ++ [b]))) :
    beforeOrSame (scopedRelation a b) :=
  (List.pairwise_cons.mp ((scoped_chain_pairwise _).mp chain)).1 b (by simp)

theorem scoped_chain_strict_endpoint (a b : ScopedLabel) (middle : List ScopedLabel)
    (chain : scopedChain (a :: (middle ++ [b])))
    (strict : strictEdge (a :: (middle ++ [b]))) :
    scopedRelation a b = .earlier := by
  induction middle generalizing a with
  | nil => simpa [strictEdge] using strict
  | cons x xs ih =>
    have hchain : beforeOrSame (scopedRelation a x) ∧ scopedChain (x :: (xs ++ [b])) := chain
    have hstrict : scopedRelation a x = .earlier ∨ strictEdge (x :: (xs ++ [b])) := strict
    have xb := scoped_chain_endpoint x b xs hchain.2
    rcases hstrict with h | h
    · exact scoped_strict_transitive a x b hchain.1 xb (Or.inl h)
    · exact scoped_strict_transitive a x b hchain.1 xb (Or.inr (ih x hchain.2 h))

theorem boolean_alignment_not_inferred :
    relation true (some (ya 2000)) (some (ya 2001)) = .earlier ∧
      relation true (some (ya 2001)) (some (ya 2002)) = .earlier ∧
      relation false (some (ya 2000)) (some (ya 2002)) = .scopeUnaligned := by decide

theorem known_endpoint_labels_not_enough_for_chain :
    scopedRelation ⟨1,1,some (ya 2000)⟩ ⟨1,1,some (ya 2002)⟩ = .earlier ∧
      scopedRelation ⟨1,1,some (ya 2000)⟩ ⟨1,1,none⟩ = .unresolved := by decide

end CommencementEvidence
