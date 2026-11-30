query "requests/{request_id}/history" verb=GET {
  api_group = "Adoptions"
  auth = "user"
  input {
    uuid request_id
    int pet_id
  }
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    util.set_header {
      value = "Vary: Authorization"
      duplicates = "append"
    }
    db.get user {
      field_name = "id"
      field_value = $auth.id
      output = ["id", "account_type"]
    } as $actor
    db.get adoption_request {
      field_name = "request_id"
      field_value = $input.request_id
      output = ["request_id", "adopter_id", "ngo_id", "pet_id"]
    } as $request
    precondition ($request != null && $request.pet_id == $input.pet_id && (($actor.account_type === "ADOTANTE" && $request.adopter_id == $auth.id) || ($actor.account_type === "ONG" && $request.ngo_id == $auth.id))) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }
    db.query adoption_request_history {
      where = $db.adoption_request_history.request_id == $input.request_id
      sort = {changed_at: "asc", id: "asc"}
      return = {type: "list", paging: {page: 1, per_page: 20, totals: false}}
      output = ["items.status", "items.actor_type", "items.changed_at"]
    } as $result
  }
  response = {data: {items: $result.items}}
  history = 0
  guid = "5TWOdL2ocJ1RjzGKF3ZQPi_xtkQ"
}
