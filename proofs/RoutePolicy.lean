import Std

namespace EquationRadar.RoutePolicy

inductive Mechanism where
  | passed | failed | unassessed
  deriving DecidableEq

structure Candidate where
  complete : Bool
  loss : Float
  mechanism : Mechanism

/-- A declared assessment requires a pass. With no assessment, a route is provisional. -/
def feasible (assessed : Bool) (row : Candidate) : Prop :=
  row.mechanism = (if assessed then Mechanism.passed else Mechanism.unassessed)

def qualifies (limit baseline : Float) (assessed : Bool) (row : Candidate) : Bool :=
  row.complete && decide (row.loss ≤ limit) && decide (row.loss < baseline) &&
    decide (row.mechanism = (if assessed then Mechanism.passed else Mechanism.unassessed))

/-- Selection scans rows in the externally fixed structure-first order. The accuracy limit
is supplied by the all-complete predictive anchor. -/
def route (limit baseline : Float) (assessed : Bool) : List Candidate → Option Candidate
  | [] => none
  | row :: rest =>
    if qualifies limit baseline assessed row then some row else route limit baseline assessed rest

theorem qualifies_iff (limit baseline : Float) (assessed : Bool) (row : Candidate) :
    qualifies limit baseline assessed row = true ↔
      row.complete = true ∧ row.loss ≤ limit ∧ row.loss < baseline ∧ feasible assessed row := by
  simp [qualifies, feasible, Bool.and_eq_true, and_assoc]

theorem selected_meets_gates (limit baseline : Float) (assessed : Bool)
    (rows : List Candidate) (selected : Candidate)
    (h : route limit baseline assessed rows = some selected) :
    selected ∈ rows ∧ selected.complete = true ∧ selected.loss ≤ limit ∧
      selected.loss < baseline ∧ feasible assessed selected := by
  induction rows with
  | nil => simp [route] at h
  | cons row tail ih =>
    by_cases hRow : qualifies limit baseline assessed row = true
    · have eq : row = selected := by simpa [route, hRow] using h
      subst selected
      exact ⟨List.mem_cons_self, (qualifies_iff limit baseline assessed row).mp hRow⟩
    · have hTail := ih (by simpa [route, hRow] using h)
      exact ⟨List.mem_cons_of_mem _ hTail.1, hTail.2⟩

theorem abstains_iff_no_qualifier (limit baseline : Float) (assessed : Bool)
    (rows : List Candidate) :
    route limit baseline assessed rows = none ↔
    ∀ row ∈ rows, ¬ (row.complete = true ∧ row.loss ≤ limit ∧
      row.loss < baseline ∧ feasible assessed row) := by
  simp only [← qualifies_iff]
  induction rows with
  | nil => simp [route]
  | cons row tail ih =>
    by_cases hRow : qualifies limit baseline assessed row = true <;>
      simp [route, hRow, ih]

#print axioms selected_meets_gates
#print axioms abstains_iff_no_qualifier

end EquationRadar.RoutePolicy
