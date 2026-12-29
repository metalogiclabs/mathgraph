import Life
open Life
set_option maxHeartbeats 50000000
def survival : List Nat := [255, 127, 63, 63, 31, 31, 31, 31, 15, 15, 15, 15, 15, 15, 15, 15, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
def rate0 : Rate := ⟨57503319,223072190,24379880⟩
theorem check0 : solve rate0 survival = (48706942022,4) := by decide +kernel
theorem deploy0 (n : Nat) (bs : List Bool) : cost rate0 survival 4 ≤ bill rate0 survival n bs := by
  have h := optimal rate0 survival n bs
  rw [check0] at h
  exact h
#print axioms deploy0
def rate1 : Rate := ⟨59796635,271817168,37614402⟩
theorem check1 : solve rate1 survival = (56613576424,8) := by decide +kernel
theorem deploy1 (n : Nat) (bs : List Bool) : cost rate1 survival 8 ≤ bill rate1 survival n bs := by
  have h := optimal rate1 survival n bs
  rw [check1] at h
  exact h
#print axioms deploy1
def rate2 : Rate := ⟨25370419,203397965,10428927⟩
theorem check2 : solve rate2 survival = (23173213667,8) := by decide +kernel
theorem deploy2 (n : Nat) (bs : List Bool) : cost rate2 survival 8 ≤ bill rate2 survival n bs := by
  have h := optimal rate2 survival n bs
  rw [check2] at h
  exact h
#print axioms deploy2
def rate3 : Rate := ⟨32447302,207510579,13074567⟩
theorem check3 : solve rate3 survival = (28744583813,8) := by decide +kernel
theorem deploy3 (n : Nat) (bs : List Bool) : cost rate3 survival 8 ≤ bill rate3 survival n bs := by
  have h := optimal rate3 survival n bs
  rw [check3] at h
  exact h
#print axioms deploy3
