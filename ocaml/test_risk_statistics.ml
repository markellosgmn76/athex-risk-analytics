let () =
  let var, es = Risk_statistics.historical_risk ~confidence:0.625 [|1.;2.;3.;4.|] in
  assert (abs_float (var -. 3.) < 1e-12);
  assert (abs_float (es -. (4. +. 0.5 *. 3.) /. 1.5) < 1e-12);
  let var, es = Risk_statistics.historical_risk ~confidence:0.75 [|1.;2.;3.;4.|] in
  assert (var = 3. && es = 4.);
  (try ignore (Risk_statistics.historical_risk ~confidence:0.95 [|nan; 1.|]); assert false
   with Invalid_argument _ -> ());
  print_endline "OCaml historical risk checks passed"
