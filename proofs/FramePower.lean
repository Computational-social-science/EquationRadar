import Std

namespace EquationRadar.FramePower

/-- Unnormalized energy of a frame of integer PCM samples. -/
def energy (frame : List Int) : Int :=
  (frame.map fun sample => sample * sample).sum

theorem energy_gain (gain : Int) (frame : List Int) :
    energy (frame.map (gain * ·)) = (gain * gain) * energy frame := by
  induction frame with
  | nil => simp [energy]
  | cons sample tail ih =>
    change (gain * sample) * (gain * sample) + energy (tail.map (gain * ·)) =
      (gain * gain) * (sample * sample + energy tail)
    rw [ih, Int.mul_add]
    congr 1
    ac_rfl

private theorem gain_square_pos {gain : Int} (h : gain ≠ 0) : 0 < gain * gain := by
  rcases Int.lt_or_lt_of_ne h with neg | pos
  · have positive : 0 < -gain := by omega
    have product := Int.mul_pos positive positive
    rwa [Int.neg_mul, Int.mul_neg, Int.neg_neg] at product
  · exact Int.mul_pos pos pos

/-- Pairwise energy ranks, including ties, are invariant when the same
nonzero gain multiplies both frames without clipping, rounding or changes
to frame membership. For frames with one common positive length, mean
square and RMS give the same ranks as these unnormalized energies. -/
theorem energy_le_gain {gain : Int} (h : gain ≠ 0) (a b : List Int) :
    energy (a.map (gain * ·)) ≤ energy (b.map (gain * ·)) ↔ energy a ≤ energy b := by
  rw [energy_gain, energy_gain]
  exact Int.mul_le_mul_left (gain_square_pos h)

theorem energy_lt_gain {gain : Int} (h : gain ≠ 0) (a b : List Int) :
    energy (a.map (gain * ·)) < energy (b.map (gain * ·)) ↔ energy a < energy b := by
  have reversed := energy_le_gain h b a
  omega

#print axioms energy_gain
#print axioms energy_le_gain
#print axioms energy_lt_gain

end EquationRadar.FramePower
