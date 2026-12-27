(* Read confidence, count, then one loss per line; output VaR and ES. *)
let () =
  try
    let confidence = float_of_string (read_line ()) in
    let n = int_of_string (read_line ()) in
    if n < 2 || n > 10000000 then invalid_arg "Invalid observation count";
    let losses = Array.init n (fun _ -> float_of_string (read_line ())) in
    let var, es = Risk_statistics.historical_risk ~confidence losses in
    Printf.printf "%.17g %.17g\n" var es
  with exn ->
    prerr_endline (Printexc.to_string exn);
    exit 1
