// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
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
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id"]
    } as $root
    precondition ($root != null) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    db.query pet_revision {
      where = $db.pet_revision.pet_id == $input.pet_id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["pet_id", "owner_id", "revision", "fields", "requests"]
    } as $current
    precondition ($current != null && $current.owner_id == $root.owner_id) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    var $request { value = $current.requests|get:$input.request_id:null }
    precondition ($request != null && (($actor.account_type === "ONG" && $root.owner_id == $auth.id) || ($actor.account_type === "ADOTANTE" && $request.adopter_id == $auth.id))) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }

  }
  response = {data: {items: ($request.history|map:{status: $$.status, changed_at: $$.changed_at, actor_type: $$.actor_type})}}
  history = 0
}
