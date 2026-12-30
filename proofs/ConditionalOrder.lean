import Std

namespace EquationRadar.ConditionalOrder

/-- Ordered pairs of distinct labelled copies of one type. -/
def typePairs (copies : Int) : Int := copies * (copies - 1)

/-- The sum over types counts matching ordered pairs of distinct labelled positions. -/
def matchingPairs (inventory : List Int) : Int :=
  (inventory.map typePairs).sum

/-- Removing a copy of one type deletes both pair orientations for every other copy. -/
theorem decrement_type_pairs (copies : Int) :
    typePairs (copies - 1) = typePairs copies - 2 * (copies - 1) := by
  unfold typePairs
  grind

/-- Selection of a positive-count type reduces the whole moment by its local decrement. -/
theorem decrement_inventory_pairs (before after : List Int) (copies : Int) :
    matchingPairs (before ++ (copies - 1) :: after) =
      matchingPairs (before ++ copies :: after) - 2 * (copies - 1) := by
  simp only [matchingPairs, List.map_append, List.map_cons, List.sum_append, List.sum_cons,
    decrement_type_pairs]
  omega

/-- The sum has one post-draw moment per labelled first-draw choice, grouped by type. -/
def weightedPostDraw (inventory : List Int) (moment : Int) : Int :=
  (inventory.map (fun copies => copies * (moment - 2 * (copies - 1)))).sum

private theorem weightedPostDraw_expand (inventory : List Int) (moment : Int) :
    weightedPostDraw inventory moment = inventory.sum * moment - 2 * matchingPairs inventory := by
  induction inventory with
  | nil => simp [weightedPostDraw, matchingPairs]
  | cons copies inventory ih =>
    unfold weightedPostDraw matchingPairs at ih ⊢
    simp only [List.map_cons, List.sum_cons, typePairs] at ih ⊢
    grind

/--
For a nonnegative stock with total B > 0 and S matching ordered pairs, this is
the cleared identity for the conditional expectation E[S' | stock] = S(B - 2)/B.
Zero-count types contribute zero weight.
-/
theorem uniform_draw_moment_numerator (inventory : List Int) :
    weightedPostDraw inventory (matchingPairs inventory) =
      matchingPairs inventory * (inventory.sum - 2) := by
  rw [weightedPostDraw_expand]
  grind

/-- For each labelled first choice there are B - 1 distinct labelled second choices. -/
def orderedDistinctChoices (inventory : List Int) (secondChoices : Int) : Int :=
  (inventory.map (fun copies => copies * secondChoices)).sum

private theorem orderedDistinctChoices_expand (inventory : List Int) (secondChoices : Int) :
    orderedDistinctChoices inventory secondChoices = inventory.sum * secondChoices := by
  induction inventory with
  | nil => simp [orderedDistinctChoices]
  | cons copies inventory ih =>
    unfold orderedDistinctChoices at ih ⊢
    simp only [List.map_cons, List.sum_cons] at ih ⊢
    grind

/--
No release occurs between these two free draws. For a nonnegative stock with
B ≥ 2, the matching numerator is S and the total number of ordered choices
is B(B - 1), giving match probability S / [B(B - 1)].
-/
theorem two_free_draw_denominator (inventory : List Int) :
    orderedDistinctChoices inventory (inventory.sum - 1) =
      inventory.sum * (inventory.sum - 1) :=
  orderedDistinctChoices_expand inventory (inventory.sum - 1)

/-- A release of a distinct type contributes just that type's matching pairs. -/
theorem release_distinct_type (inventory : List Int) (copies : Int) :
    matchingPairs (copies :: inventory) = typePairs copies + matchingPairs inventory := by
  simp [matchingPairs]

private theorem binary_choice_partition (choices : List Bool) :
    choices.countP id + choices.countP not = choices.length := by
  induction choices with
  | nil => rfl
  | cons marked choices ih =>
    cases marked <;> simp at ih ⊢ <;> omega

/--
One marked, labelled copy survives exactly B - 1 of B equally likely draws.
Other copies of the same type are unmarked.
-/
theorem labelled_copy_survival (choices : List Bool) (oneMarked : choices.countP id = 1) :
    choices.countP not = choices.length - 1 := by
  have partition := binary_choice_partition choices
  omega

inductive Event where
  | release (copies : Nat)
  | freeDraw

def stockDelta : Event → Int
  | .release copies => (copies : Int)
  | .freeDraw => -1

/-- One free draw decrements any available type; a release supplies a fresh type. -/
inductive StockStep : List Int → Event → List Int → Prop where
  | release (stock : List Int) (copies : Nat) :
      StockStep stock (.release copies) ((copies : Int) :: stock)
  | freeDraw (before after : List Int) (copies : Int) (available : 0 < copies) :
      StockStep (before ++ copies :: after) .freeDraw (before ++ (copies - 1) :: after)

theorem stock_step_total {start finish : List Int} {event : Event}
    (step : StockStep start event finish) :
    finish.sum = start.sum + stockDelta event := by
  cases step <;> simp [stockDelta, List.sum_append] <;> omega

inductive StockReplay : List Int → List Event → List Int → Prop where
  | nil (stock : List Int) : StockReplay stock [] stock
  | cons {start middle finish : List Int} {event : Event} {events : List Event} :
      StockStep start event middle → StockReplay middle events finish →
      StockReplay start (event :: events) finish

/-- Over any valid prefix, the total is initial stock plus releases minus free draws. -/
theorem stock_replay_total {start finish : List Int} {events : List Event}
    (replay : StockReplay start events finish) :
    finish.sum = start.sum + (events.map stockDelta).sum := by
  induction replay with
  | nil => simp
  | cons first _ remaining =>
    have change := stock_step_total first
    simp only [List.map_cons, List.sum_cons]
    omega

/--
For any two valid executions through the same schedule prefix, the number of
labelled choices for the next free draw is the same despite different earlier draws.
-/
theorem stock_total_independent_of_draws {start left right : List Int} {events : List Event}
    (leftReplay : StockReplay start events left) (rightReplay : StockReplay start events right) :
    left.sum = right.sum := by
  rw [stock_replay_total leftReplay, stock_replay_total rightReplay]

example : matchingPairs [3, 1] = 6 ∧ weightedPostDraw [3, 1] 6 = 12 ∧
    orderedDistinctChoices [3, 1] 3 = 12 := by decide

example : [false, true, false, false].countP not = 3 := by decide

#print axioms decrement_type_pairs
#print axioms decrement_inventory_pairs
#print axioms uniform_draw_moment_numerator
#print axioms two_free_draw_denominator
#print axioms release_distinct_type
#print axioms labelled_copy_survival
#print axioms stock_step_total
#print axioms stock_replay_total
#print axioms stock_total_independent_of_draws

end EquationRadar.ConditionalOrder
