import Std

namespace EquationRadar.ZipfCoordinates

def atLeast (cutoff : Nat) (counts : List Nat) : Nat :=
  counts.countP (fun count => decide (cutoff ≤ count))

def exactly (cutoff : Nat) (counts : List Nat) : Nat :=
  counts.countP (fun count => count == cutoff)

/-- Integer count thresholds partition every type, including ties, with no sorting needed. -/
theorem cutoff_partition (counts : List Nat) (cutoff : Nat) :
    atLeast cutoff counts = exactly cutoff counts + atLeast (cutoff + 1) counts := by
  induction counts with
  | nil => rfl
  | cons count counts ih =>
    unfold atLeast exactly at ih ⊢
    by_cases equal : count = cutoff
    · simp [equal] at ih ⊢
      omega
    · by_cases greater : cutoff + 1 ≤ count
      · have enough : cutoff ≤ count := by omega
        simp [equal, greater, enough] at ih ⊢
        omega
      · have small : ¬ cutoff ≤ count := by omega
        simp [equal, greater, small] at ih ⊢
        omega

private theorem atLeast_zero (cutoff : Nat) (counts : List Nat)
    (below : ∀ count ∈ counts, count < cutoff) : atLeast cutoff counts = 0 := by
  induction counts with
  | nil => rfl
  | cons count counts ih =>
    have small : ¬ cutoff ≤ count := by
      have := below count (by simp)
      omega
    have rest := ih (fun other member => below other (List.mem_cons_of_mem _ member))
    simpa [atLeast, small] using rest

/--
For a descending count list, a zero-based rank meets the threshold exactly when
it falls within the first atLeast cutoff counts. The optional lookup excludes
out-of-range ranks even when the cutoff is zero.
-/
theorem rank_cutoff_iff (counts : List Nat) (cutoff rank : Nat)
    (descending : counts.Pairwise (fun first second => second ≤ first)) :
    (counts[rank]?.any (fun count => decide (cutoff ≤ count))) = true ↔
      rank < atLeast cutoff counts := by
  induction counts generalizing rank with
  | nil => simp [atLeast]
  | cons count counts ih =>
    have ordered := List.pairwise_cons.mp descending
    by_cases enough : cutoff ≤ count
    · cases rank with
      | zero => simp [atLeast, enough]
      | succ rank =>
        have rest := ih rank ordered.2
        simp [atLeast] at rest
        simp [atLeast, enough, rest]
    · have below : ∀ other ∈ counts, other < cutoff := by
        intro other member
        have := ordered.1 other member
        omega
      have noTail := atLeast_zero cutoff counts below
      have noHead : atLeast cutoff (count :: counts) = 0 := by
        apply atLeast_zero
        intro other member
        rcases List.mem_cons.mp member with same | tailMember
        · subst other
          omega
        · exact below other tailMember
      rw [noHead]
      cases rank with
      | zero => simp [enough]
      | succ rank =>
        have rest := ih rank ordered.2
        rw [noTail] at rest
        have noRank : ¬ (counts[rank]?.any (fun value => decide (cutoff ≤ value))) = true :=
          fun hit => Nat.not_lt_zero rank (rest.mp hit)
        simp [noRank]

/-- The prefix vocabulary includes the empty prefix and each subsequent token. -/
def prefixVocabulary (words : List Bool) : List Nat :=
  (List.range (words.length + 1)).map (fun length => ((words.take length).eraseDups).length)

/-- Repeated adjacent tokens count once per adjacent pair. -/
def adjacentRepeats (words : List Bool) : Nat :=
  (words.zip words.tail).countP (fun pair => pair.1 == pair.2)

/-- Histogram in the fixed token order a, b, with false encoding a. -/
def binaryHistogram (words : List Bool) : List Nat :=
  [words.count false, words.count true]

private def aabbab : List Bool := [false, false, true, true, false, true]
private def aaabbb : List Bool := [false, false, false, true, true, true]
private def aababb : List Bool := [false, false, true, false, true, true]
private def aabbba : List Bool := [false, false, true, true, true, false]

/-- A fixed full histogram does not identify the vocabulary-growth sequence. -/
theorem same_histogram_different_prefix :
    binaryHistogram aabbab = [3, 3] ∧ binaryHistogram aaabbb = [3, 3] ∧
    prefixVocabulary aabbab = [0, 1, 1, 2, 2, 2, 2] ∧
    prefixVocabulary aaabbb = [0, 1, 1, 1, 2, 2, 2] := by
  decide

/-- Even the full histogram and every prefix vocabulary size leave repeats unidentified. -/
theorem same_prefix_different_repeats :
    binaryHistogram aababb = [3, 3] ∧ binaryHistogram aabbba = [3, 3] ∧
    prefixVocabulary aababb = [0, 1, 1, 2, 2, 2, 2] ∧
    prefixVocabulary aabbba = [0, 1, 1, 2, 2, 2, 2] ∧
    adjacentRepeats aababb = 2 ∧ adjacentRepeats aabbba = 3 := by
  decide

/-- Same-type ordered position pairs when drawing twice with replacement. -/
def redrawPairs (counts : List Nat) : Nat :=
  (counts.map (fun count => count * count)).sum

/-- Same-type ordered pairs of distinct positions, as required without replacement. -/
def distinctPositionPairs (counts : List Nat) : Nat :=
  (counts.map (fun count => count * (count - 1))).sum

/-- The redraw numerator adds exactly one diagonal pair per token. -/
theorem redraw_pair_decomposition (counts : List Nat) :
    redrawPairs counts = distinctPositionPairs counts + counts.sum := by
  induction counts with
  | nil => rfl
  | cons count counts ih =>
    have split : count * count = count * (count - 1) + count := by
      cases count with
      | zero => simp
      | succ count => simp [Nat.mul_succ]
    unfold redrawPairs distinctPositionPairs at ih ⊢
    simp only [List.map_cons, List.sum_cons, split]
    omega

def absoluteError (prediction target : Int) : Int :=
  max (prediction - target) (target - prediction)

/-- A common integer prediction incurs at least half the target separation at one case. -/
theorem shared_prediction_half_gap (prediction lower upper : Int) :
    upper - lower ≤ 2 * max (absoluteError prediction lower) (absoluteError prediction upper) := by
  unfold absoluteError
  omega

example : atLeast 2 [4, 2, 2, 1] = 3 ∧ exactly 2 [4, 2, 2, 1] = 2 ∧
    atLeast 3 [4, 2, 2, 1] = 1 := by decide

example : redrawPairs [3, 3] = 18 ∧ distinctPositionPairs [3, 3] = 12 := by decide

example : 6 - (2 : Int) = 2 * max (absoluteError 4 2) (absoluteError 4 6) := by decide

#print axioms cutoff_partition
#print axioms rank_cutoff_iff
#print axioms same_histogram_different_prefix
#print axioms same_prefix_different_repeats
#print axioms redraw_pair_decomposition
#print axioms shared_prediction_half_gap

end EquationRadar.ZipfCoordinates
