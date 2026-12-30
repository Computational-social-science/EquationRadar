import Std

namespace EquationRadar.SpeakerOrder

/-- Each row holds the remaining labelled copies of one word type in two speaker codes. -/
abbrev Stock := List (Int × Int)

def leftSize (stock : Stock) : Int := (stock.map Prod.fst).sum

def rightSize (stock : Stock) : Int := (stock.map Prod.snd).sum

/-- For each type, any left copy can match any right copy. The codes are distinct. -/
def crossMatches (stock : Stock) : Int :=
  (stock.map (fun counts => counts.1 * counts.2)).sum

/-- Count ordered choices whose two speaker codes are left and right, respectively. -/
def crossChoices (stock : Stock) : Int :=
  (stock.map (fun counts => counts.1 * rightSize stock)).sum

private theorem distribute_left_counts (stock : Stock) (choices : Int) :
    (stock.map (fun counts => counts.1 * choices)).sum = leftSize stock * choices := by
  induction stock with
  | nil => simp [leftSize]
  | cons counts stock ih =>
    simp only [leftSize, List.map_cons, List.sum_cons] at ih ⊢
    grind

/--
For nonnegative stocks with both code totals positive, the two-draw match
probability before any release is crossMatches / crossChoices.
-/
theorem cross_choice_denominator (stock : Stock) :
    crossChoices stock = leftSize stock * rightSize stock :=
  distribute_left_counts stock (rightSize stock)

/-- Drawing a left copy of an available type deletes its right-side matches. -/
theorem draw_left (before after : Stock) (l r : Int) :
    crossMatches (before ++ (l - 1, r) :: after) =
      crossMatches (before ++ (l, r) :: after) - r := by
  simp only [crossMatches, List.map_append, List.map_cons, List.sum_append, List.sum_cons]
  grind

/-- Drawing a right copy of an available type deletes its left-side matches. -/
theorem draw_right (before after : Stock) (l r : Int) :
    crossMatches (before ++ (l, r - 1) :: after) =
      crossMatches (before ++ (l, r) :: after) - l := by
  simp only [crossMatches, List.map_append, List.map_cons, List.sum_append, List.sum_cons]
  grind

/-- The first-draw multiplicity of each type in the left code is its left stock. -/
def weightedAfterLeft (stock : Stock) (moment : Int) : Int :=
  (stock.map (fun counts => counts.1 * (moment - counts.2))).sum

/-- The first-draw multiplicity of each type in the right code is its right stock. -/
def weightedAfterRight (stock : Stock) (moment : Int) : Int :=
  (stock.map (fun counts => counts.2 * (moment - counts.1))).sum

private theorem weighted_left_expand (stock : Stock) (moment : Int) :
    weightedAfterLeft stock moment = leftSize stock * moment - crossMatches stock := by
  induction stock with
  | nil => simp [weightedAfterLeft, leftSize, crossMatches]
  | cons counts stock ih =>
    simp only [weightedAfterLeft, leftSize, crossMatches, List.map_cons, List.sum_cons] at ih ⊢
    grind

private theorem weighted_right_expand (stock : Stock) (moment : Int) :
    weightedAfterRight stock moment = rightSize stock * moment - crossMatches stock := by
  induction stock with
  | nil => simp [weightedAfterRight, rightSize, crossMatches]
  | cons counts stock ih =>
    simp only [weightedAfterRight, rightSize, crossMatches, List.map_cons, List.sum_cons] at ih ⊢
    grind

/-- The numerator of the expected post-draw cross moment, for a uniform left draw. -/
theorem weighted_left_draw (stock : Stock) :
    weightedAfterLeft stock (crossMatches stock) =
      (leftSize stock - 1) * crossMatches stock := by
  rw [weighted_left_expand]
  grind

/-- The numerator of the expected post-draw cross moment, for a uniform right draw. -/
theorem weighted_right_draw (stock : Stock) :
    weightedAfterRight stock (crossMatches stock) =
      (rightSize stock - 1) * crossMatches stock := by
  rw [weighted_right_expand]
  grind

/-- A globally new type releases u and v copies into the two remaining stocks. -/
theorem release_distinct_type (stock : Stock) (u v : Int) :
    crossMatches ((u, v) :: stock) = u * v + crossMatches stock := by
  simp [crossMatches]

/--
Reverse mixture for two distinct codes after a new type releases u and v copies.
The new denominator partitions into neither, left only, right only and both new.
Only neither and both can match. The second equality clears the old denominator
on both sides of the numerator update, where oldD / (l*r) is the old match rate
when l*r is positive. When l*r is zero, the neither-new count is zero.
-/
theorem reverse_cross_mixture (l r u v oldD : Int) :
    (l + u) * (r + v) = l * r + u * r + l * v + u * v ∧
    (oldD + u * v) * (l * r) = u * v * (l * r) + (l * r) * oldD := by
  constructor <;> grind

/--
Reverse mixture for two draws in one code after a new type releases u copies.
One new and one old copy admit 2*b*u ordered pairs, all of which mismatch.
The second equality clears the old denominator b*(b-1) on both sides.
-/
theorem reverse_same_code_mixture (b u oldD : Int) :
    (b + u) * (b + u - 1) = b * (b - 1) + 2 * b * u + u * (u - 1) ∧
    (oldD + u * (u - 1)) * (b * (b - 1)) =
      u * (u - 1) * (b * (b - 1)) + (b * (b - 1)) * oldD := by
  constructor <;> grind

inductive Word where
  | a | b
  deriving DecidableEq

inductive Speaker where
  | one | two
  deriving DecidableEq

def firstPosition (word : Word) : List Word → Option Nat
  | [] => none
  | current :: rest =>
    if current = word then some 1 else (firstPosition word rest).map Nat.succ

def wordCount (slots : List (Word × Speaker)) (word : Word) (speaker : Speaker) : Nat :=
  slots.countP (fun slot => decide (slot = (word, speaker)))

structure M2Inputs where
  firstA : Option Nat
  firstB : Option Nat
  speakers : List Speaker
  aOne : Nat
  aTwo : Nat
  bOne : Nat
  bTwo : Nat
  deriving DecidableEq

def m2Inputs (words : List Word) (speakers : List Speaker) : M2Inputs :=
  let slots := words.zip speakers
  ⟨firstPosition .a words, firstPosition .b words, speakers,
    wordCount slots .a .one, wordCount slots .a .two,
    wordCount slots .b .one, wordCount slots .b .two⟩

def immediateRepeats : List Word → Nat
  | first :: second :: rest =>
    (if first = second then 1 else 0) + immediateRepeats (second :: rest)
  | _ => 0

def firstWitness : List Word := [.a, .a, .b, .a, .b, .b]

def secondWitness : List Word := [.a, .a, .b, .b, .b, .a]

def witnessSpeakers : List Speaker := [.one, .one, .two, .two, .one, .two]

def witnessInputs : M2Inputs := ⟨some 1, some 3, witnessSpeakers, 2, 1, 1, 2⟩

/-- AABABB and AABBBA match the fixed M2 inputs and have different repeat counts. -/
theorem ambiguity_witness :
    m2Inputs firstWitness witnessSpeakers = witnessInputs ∧
    m2Inputs secondWitness witnessSpeakers = witnessInputs ∧
    immediateRepeats firstWitness = 2 ∧
    immediateRepeats secondWitness = 3 := by decide

/-- An integer prediction using just the fixed inputs cannot give both observed counts. -/
theorem no_exact_prediction_on_both (predict : M2Inputs → Int) :
    ¬ (predict (m2Inputs firstWitness witnessSpeakers) = immediateRepeats firstWitness ∧
      predict (m2Inputs secondWitness witnessSpeakers) = immediateRepeats secondWitness) := by
  obtain ⟨firstInputs, secondInputs, firstRepeats, secondRepeats⟩ := ambiguity_witness
  intro predictions
  rw [firstInputs, secondInputs, firstRepeats, secondRepeats] at predictions
  omega

/-- Paired loss difference equals a product of the prediction contrast and residual sum. -/
theorem paired_squared_error (observed first second : Int) :
    (observed - first) ^ 2 - (observed - second) ^ 2 =
      (second - first) * (2 * observed - first - second) := by
  grind

#print axioms cross_choice_denominator
#print axioms draw_left
#print axioms draw_right
#print axioms weighted_left_draw
#print axioms weighted_right_draw
#print axioms release_distinct_type
#print axioms reverse_cross_mixture
#print axioms reverse_same_code_mixture
#print axioms ambiguity_witness
#print axioms no_exact_prediction_on_both
#print axioms paired_squared_error

end EquationRadar.SpeakerOrder
