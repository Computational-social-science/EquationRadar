import Std

namespace EquationRadar

/-- One record per scheduled attempt. A missing submission is represented by none. -/
structure FrozenAttempt (Answer : Type) where
  exported : List Answer
  selected : Option Answer

def selectedIncluded {Answer : Type} (attempt : FrozenAttempt Answer) : Prop :=
  ∀ answer, attempt.selected = some answer → answer ∈ attempt.exported

def archiveHit {Answer : Type} (verified : Answer → Bool)
    (attempt : FrozenAttempt Answer) : Bool :=
  attempt.exported.any verified

def selectionHit {Answer : Type} (verified : Answer → Bool)
    (attempt : FrozenAttempt Answer) : Bool :=
  attempt.selected.any verified

def hitWithoutSelection {Answer : Type} (verified : Answer → Bool)
    (attempt : FrozenAttempt Answer) : Bool :=
  archiveHit verified attempt && !selectionHit verified attempt

/-- Inclusion of the selected version and the same verification predicate are essential. -/
theorem selection_implies_archive_hit {Answer : Type} (verified : Answer → Bool)
    (attempt : FrozenAttempt Answer) (included : selectedIncluded attempt) :
    selectionHit verified attempt = true → archiveHit verified attempt = true := by
  intro selected
  cases h : attempt.selected with
  | none => simp [selectionHit, h] at selected
  | some answer =>
    have verifiedAnswer : verified answer = true := by simpa [selectionHit, h] using selected
    exact List.any_eq_true.mpr ⟨answer, included answer h, verifiedAnswer⟩

/-- Any verified hit is either selected successfully or missed by selection, exactly once. -/
theorem recovery_count_partition {Answer : Type} (verified : Answer → Bool)
    (schedule : List (FrozenAttempt Answer))
    (included : ∀ attempt ∈ schedule, selectedIncluded attempt) :
    schedule.countP (archiveHit verified) =
      schedule.countP (selectionHit verified) + schedule.countP (hitWithoutSelection verified) := by
  induction schedule with
  | nil => rfl
  | cons attempt schedule ih =>
    have headIncluded := included attempt (by simp)
    have hitIfSelected := selection_implies_archive_hit verified attempt headIncluded
    have tail := ih (fun row member => included row (List.mem_cons_of_mem _ member))
    cases hit : archiveHit verified attempt <;>
      cases picked : selectionHit verified attempt <;>
      simp_all [hitWithoutSelection] <;> omega

/-- The subtraction occurs on one schedule, including unsuccessful or missing attempts. -/
theorem recovery_count_difference {Answer : Type} (verified : Answer → Bool)
    (schedule : List (FrozenAttempt Answer))
    (included : ∀ attempt ∈ schedule, selectedIncluded attempt) :
    schedule.countP (archiveHit verified) - schedule.countP (selectionHit verified) =
      schedule.countP (hitWithoutSelection verified) := by
  have partition := recovery_count_partition verified schedule included
  omega

theorem selectedCount_le_hitCount {Answer : Type} (verified : Answer → Bool)
    (schedule : List (FrozenAttempt Answer))
    (included : ∀ attempt ∈ schedule, selectedIncluded attempt) :
    schedule.countP (selectionHit verified) ≤ schedule.countP (archiveHit verified) ∧
      schedule.countP (archiveHit verified) ≤ schedule.length := by
  have partition := recovery_count_partition verified schedule included
  exact ⟨by omega, List.countP_le_length⟩

/-- Strict Tier C checks on one frozen submission. -/
structure RecoveryJudge (Answer : Type) where
  exactIdentity : Answer → Bool
  restrictions : Answer → Bool
  finitePredictions : Answer → Bool
  interpolation : Answer → Bool
  lowerExtrapolation : Answer → Bool
  upperExtrapolation : Answer → Bool

def jointRecovery {Answer : Type} (judge : RecoveryJudge Answer)
    (submission : Option Answer) : Bool :=
  submission.any fun answer =>
    judge.exactIdentity answer && judge.restrictions answer && judge.finitePredictions answer &&
      judge.interpolation answer && judge.lowerExtrapolation answer &&
      judge.upperExtrapolation answer

/-- A single submitted answer must pass every required check. -/
theorem jointRecovery_iff {Answer : Type} (judge : RecoveryJudge Answer)
    (submission : Option Answer) :
    jointRecovery judge submission = true ↔
      ∃ answer, submission = some answer ∧
        judge.exactIdentity answer = true ∧ judge.restrictions answer = true ∧
        judge.finitePredictions answer = true ∧ judge.interpolation answer = true ∧
        judge.lowerExtrapolation answer = true ∧ judge.upperExtrapolation answer = true := by
  cases submission <;> simp [jointRecovery, and_assoc]

/-- Stratum 0 denotes clean training, and positive labels denote the noisy strata. -/
structure StratifiedAttempt (Outcome : Type) where
  noiseStratum : Nat
  outcome : Outcome

def cleanProjection {Outcome : Type} (schedule : List (StratifiedAttempt Outcome)) :
    List (StratifiedAttempt Outcome) :=
  schedule.filter (fun row => row.noiseStratum == 0)

/-- Replace outcomes only in noisy strata, keeping the scheduled rows and labels fixed. -/
def editNoisy {Outcome : Type} (edit : StratifiedAttempt Outcome → Outcome)
    (schedule : List (StratifiedAttempt Outcome)) : List (StratifiedAttempt Outcome) :=
  schedule.map fun row =>
    if row.noiseStratum == 0 then row else { row with outcome := edit row }

theorem clean_projection_noisy_edit {Outcome : Type} (edit : StratifiedAttempt Outcome → Outcome)
    (schedule : List (StratifiedAttempt Outcome)) :
    cleanProjection (editNoisy edit schedule) = cleanProjection schedule := by
  induction schedule with
  | nil => rfl
  | cons row schedule ih =>
    by_cases clean : row.noiseStratum = 0 <;>
      simp [editNoisy, cleanProjection, clean] at ih ⊢ <;> simp [ih]

/-- The clean numerator under any row judge and its scheduled denominator are invariant. -/
theorem clean_count_noisy_edit {Outcome : Type} (edit : StratifiedAttempt Outcome → Outcome)
    (schedule : List (StratifiedAttempt Outcome)) (passes : StratifiedAttempt Outcome → Bool) :
    (cleanProjection (editNoisy edit schedule)).countP passes =
      (cleanProjection schedule).countP passes ∧
    (cleanProjection (editNoisy edit schedule)).length = (cleanProjection schedule).length := by
  rw [clean_projection_noisy_edit]
  simp

private def testSchedule : List (FrozenAttempt Bool) :=
  [⟨[true, false], some true⟩, ⟨[true, false], some false⟩, ⟨[], none⟩]

example : testSchedule.length = 3 ∧ testSchedule.countP (archiveHit id) = 2 ∧
    testSchedule.countP (selectionHit id) = 1 ∧
    testSchedule.countP (hitWithoutSelection id) = 1 := by decide

/-- Counterexample to the selection bound when the exported version may be omitted. -/
theorem selection_without_inclusion_can_exceed_archive :
    ∃ schedule : List (FrozenAttempt Bool),
      schedule.countP (selectionHit id) > schedule.countP (archiveHit id) := by
  exact ⟨[⟨[], some true⟩], by decide⟩

private def testJudge : RecoveryJudge Bool :=
  ⟨id, fun _ => true, fun _ => true, fun _ => true, fun _ => true, not⟩

/-- An archive with a witness for each separate check can still lack a joint success. -/
theorem disjoint_checks_do_not_combine :
    archiveHit testJudge.exactIdentity ⟨[true, false], some true⟩ = true ∧
      archiveHit testJudge.upperExtrapolation ⟨[true, false], some true⟩ = true ∧
      jointRecovery testJudge (some true) = false ∧
      jointRecovery testJudge (some false) = false := by
  decide

example : jointRecovery (⟨id, id, id, id, id, id⟩ : RecoveryJudge Bool) (some true) = true ∧
    jointRecovery testJudge none = false := by decide

private def testStrata : List (StratifiedAttempt Bool) := [⟨0, true⟩, ⟨1, false⟩, ⟨0, false⟩]

example : (editNoisy (fun _ => true) testStrata).countP (fun row => row.outcome) = 2 ∧
    (cleanProjection (editNoisy (fun _ => true) testStrata)).countP (fun row => row.outcome) = 1 ∧
    (cleanProjection (editNoisy (fun _ => true) testStrata)).length = 2 := by decide

#print axioms selection_implies_archive_hit
#print axioms recovery_count_partition
#print axioms recovery_count_difference
#print axioms selectedCount_le_hitCount
#print axioms jointRecovery_iff
#print axioms clean_projection_noisy_edit
#print axioms clean_count_noisy_edit
#print axioms selection_without_inclusion_can_exceed_archive
#print axioms disjoint_checks_do_not_combine

end EquationRadar
