(** Pure financial calculations. Input prices must be finite and positive. *)

let check_price p =
  if not (Float.is_finite p) || p <= 0.0 then
    invalid_arg "Price must be finite and positive"

let check_result result =
  if not (Float.is_finite result) then invalid_arg "Non-finite result";
  result

let simple_return previous_price current_price =
  check_price previous_price;
  check_price current_price;
  check_result (current_price /. previous_price -. 1.0)

let log_return previous_price current_price =
  check_price previous_price;
  check_price current_price;
  (* Subtract logs to avoid overflow in the price ratio. *)
  check_result (log current_price -. log previous_price)

let price_returns prices =
  let rec loop acc = function
    | p0 :: (p1 :: _ as rest) ->
        loop (simple_return p0 p1 :: acc) rest
    | _ -> List.rev acc
  in
  match prices with
  | _ :: _ :: _ -> loop [] prices
  | _ -> invalid_arg "At least two prices are required"

let position_pnl ~quantity ~initial_price ~final_price =
  if not (Float.is_finite quantity) || quantity < 0.0 then
    invalid_arg "Quantity must be finite and non-negative";
  check_price initial_price;
  check_price final_price;
  check_result (quantity *. (final_price -. initial_price))
