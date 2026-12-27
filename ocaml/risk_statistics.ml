(** Pure risk statistics; loss is positive for a negative return. *)
let historical_risk ~confidence losses =
  let n = Array.length losses in
  if n < 2 || not (Float.is_finite confidence) || confidence <= 0. || confidence >= 1.
     || not (Array.for_all Float.is_finite losses) then
    invalid_arg "Invalid loss sample or confidence";
  let sorted = Array.copy losses in
  Array.sort Float.compare sorted;
  let round_rank v = Float.round (v *. 1e12) /. 1e12 in
  let rank = int_of_float (ceil (round_rank (confidence *. float_of_int n))) in
  let tail = round_rank ((1. -. confidence) *. float_of_int n) in
  let k = int_of_float tail in
  let total = ref 0. in
  for i = 0 to k - 1 do
    total := !total +. sorted.(n - 1 - i)
  done;
  let fraction = tail -. float_of_int k in
  if fraction > 0. then total := !total +. fraction *. sorted.(n - 1 - k);
  let var = sorted.(max 0 (rank - 1)) in
  let es = if tail > 0. then !total /. tail else sorted.(n - 1) in
  if not (Float.is_finite var && Float.is_finite es) then invalid_arg "Non-finite result";
  (var, es)
