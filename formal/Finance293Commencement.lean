-- Source-bound literal list audit; no claim of legal effect.
namespace Finance293Commencement
def excluded : List Nat := [4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
def specified : List Nat := [4, 5, 6, 9, 10, 11, 15, 16, 17, 18, 19, 20, 21, 2, 7, 12, 13, 14]
def uncovered : List Nat := excluded.filter (fun n => !(specified.contains n))
def unexpected : List Nat := specified.filter (fun n => !(excluded.contains n))
theorem uncovered_identifiers : uncovered = [22] := by decide
theorem unexpected_identifiers : unexpected = [2] := by decide
def hypotheticalRepair : List Nat := specified.map (fun n => if n == 2 then 22 else n)
theorem repair_covers_exclusions : excluded.all (fun n => hypotheticalRepair.contains n) = true := by decide
theorem repair_has_no_extra_identifiers : hypotheticalRepair.all (fun n => excluded.contains n) = true := by decide
-- HypotheticalRepair is a proposed one-token change, not enacted law.
end Finance293Commencement
