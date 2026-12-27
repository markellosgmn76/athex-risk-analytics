open Financial_math

let close actual expected =
  if abs_float (actual -. expected) > 1e-12 || not (Float.is_finite actual) then
    failwith (Printf.sprintf "Expected %.17g, got %.17g" expected actual)

let rejects fn =
  match fn () with
  | exception Invalid_argument _ -> ()
  | _ -> failwith "Expected Invalid_argument"

let () =
  (* Invented numbers are deterministic unit test fixtures, not market observations. *)
  close (simple_return 100.0 110.0) 0.1;
  close (log_return 100.0 110.0) (log 1.1);
  List.iter2 close (price_returns [100.0; 110.0; 99.0]) [0.1; -0.1];
  close (position_pnl ~quantity:1000.0 ~initial_price:10.0 ~final_price:9.5) (-500.0);
  rejects (fun () -> simple_return 0.0 1.0);
  rejects (fun () -> simple_return 1.0 nan);
  rejects (fun () -> simple_return 1.0 infinity);
  rejects (fun () -> price_returns [100.0]);
  rejects (fun () -> position_pnl ~quantity:(-1.0) ~initial_price:1.0 ~final_price:2.0);
  print_endline "OCaml financial math checks passed"
