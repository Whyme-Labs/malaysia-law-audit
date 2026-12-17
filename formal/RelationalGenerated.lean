/- Generated from the review-only relational IR. Finite closed fixtures only.
   These conditional equalities do not prove legal interpretation or unbounded semantics. -/
namespace MalaysiaLawRelational

theorem commissioner_0 (b0 b1 b2 b3 : Bool) :
    ((true && b0) && (!false)) = b0 := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem subject_0 (b0 b1 b2 b3 : Bool) :
    (((true && b0) && b2) && (!false)) = (b0 && b2) := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem commissioner_1 (b0 b1 b2 b3 : Bool) :
    ((true && b1) && (!false)) = b1 := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem subject_1 (b0 b1 b2 b3 : Bool) :
    (((true && b1) && b3) && (!false)) = (b1 && b3) := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_0_1_1 (b0 b1 b2 b3 : Bool) :
    ((true && false && (!true) && true && b0 && true) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_0_1_1 (b0 b1 b2 b3 : Bool) :
    (((true && false && (!true) && true && b0 && true) && b2) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_0_1_2 (b0 b1 b2 b3 : Bool) :
    ((true && true && (!false) && true && b0 && true) && (!false)) = b0 := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_0_1_2 (b0 b1 b2 b3 : Bool) :
    (((true && true && (!false) && true && b0 && true) && b2) && (!false)) = (b0 && b2) := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_0_2_1 (b0 b1 b2 b3 : Bool) :
    ((false && false && (!false) && true && b0 && true) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_0_2_1 (b0 b1 b2 b3 : Bool) :
    (((false && false && (!false) && true && b0 && true) && false) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_0_2_2 (b0 b1 b2 b3 : Bool) :
    ((false && false && (!true) && true && b0 && true) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_0_2_2 (b0 b1 b2 b3 : Bool) :
    (((false && false && (!true) && true && b0 && true) && false) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_1_1_1 (b0 b1 b2 b3 : Bool) :
    ((true && false && (!true) && true && b1 && true) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_1_1_1 (b0 b1 b2 b3 : Bool) :
    (((true && false && (!true) && true && b1 && true) && b3) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_1_1_2 (b0 b1 b2 b3 : Bool) :
    ((true && true && (!false) && true && b1 && true) && (!false)) = b1 := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_1_1_2 (b0 b1 b2 b3 : Bool) :
    (((true && true && (!false) && true && b1 && true) && b3) && (!false)) = (b1 && b3) := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_1_2_1 (b0 b1 b2 b3 : Bool) :
    ((false && false && (!false) && true && b1 && true) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_1_2_1 (b0 b1 b2 b3 : Bool) :
    (((false && false && (!false) && true && b1 && true) && false) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem request_1_2_2 (b0 b1 b2 b3 : Bool) :
    ((false && false && (!true) && true && b1 && true) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem transmit_1_2_2 (b0 b1 b2 b3 : Bool) :
    (((false && false && (!true) && true && b1 && true) && false) && (!false)) = false := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> rfl

theorem same_certificate (b0 b1 b2 b3 b4 b5 : Bool) :
    ((true && true) && (!((b0 && b1 && b2) || (b3 && b4 && b5)))) = (!((b0 && b1 && b2) || (b3 && b4 && b5))) := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> cases b4 <;> cases b5 <;> rfl

theorem plant_0 (b0 b1 : Bool) :
    ((true && true) && (!((true && b0 && true) || (false && b1 && true)))) = (!b0) := by
  cases b0 <;> cases b1 <;> rfl

theorem joint_conflict_0 (b0 b1 : Bool) :
    (((true && true) && (!((true && b0 && true) || (false && b1 && true)))) && (true && (!false))) = (!b0) := by
  cases b0 <;> cases b1 <;> rfl

theorem all_plants_0 (b0 b1 : Bool) :
    ((((true && b0 && true) || (false && b1 && true)) && ((false && b0 && true) || (true && b1 && true))) && (!false)) = (b0 && b1) := by
  cases b0 <;> cases b1 <;> rfl

theorem plant_1 (b0 b1 : Bool) :
    ((true && true) && (!((false && b0 && true) || (true && b1 && true)))) = (!b1) := by
  cases b0 <;> cases b1 <;> rfl

theorem joint_conflict_1 (b0 b1 : Bool) :
    (((true && true) && (!((false && b0 && true) || (true && b1 && true)))) && (true && (!false))) = (!b1) := by
  cases b0 <;> cases b1 <;> rfl

theorem all_plants_1 (b0 b1 : Bool) :
    ((((true && b0 && true) || (false && b1 && true)) && ((false && b0 && true) || (true && b1 && true))) && (!false)) = (b0 && b1) := by
  cases b0 <;> cases b1 <;> rfl

theorem mutation_wrong_breach_0 :
    (((true && true) && (false || true)) && (!false)) ≠ (true && false) := by decide

theorem mutation_wrong_breach_1 :
    (((true && true) && (true || false)) && (!false)) ≠ (true && false) := by decide

theorem mutation_wrong_request_0 :
    (((true && true && (!false) && true && true && true) && (false || true)) && (!false)) ≠ (true && false) := by decide

theorem mutation_wrong_request_1 :
    (((true && true && (!false) && true && true && true) && (true || false)) && (!false)) ≠ (true && false) := by decide

theorem mutation_split_certificate :
    ((true && true) && (!((false || true) && (true || false) && (true || false)))) ≠ (!((false && true && true) || (true && false && false))) := by decide

end MalaysiaLawRelational
