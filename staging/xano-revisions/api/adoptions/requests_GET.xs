// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
query "requests" verb=GET {
  api_group = "Adoptions"
  auth = "user"
  input {
    int page?=1 filters=min:1
    int per_page?=20 filters=min:1|max:20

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
    db.query adoption_request_index {
      where = ($actor.account_type == "ADOTANTE" && $db.adoption_request_index.adopter_id == $auth.id) || ($actor.account_type == "ONG" && $db.adoption_request_index.ngo_id == $auth.id)
      sort = {created_at: "desc", id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.request_id", "items.pet_id", "items.adopter_id", "items.ngo_id"]
    } as $result
    var $items { value = [] }
    foreach ($result.items) {
      each as $row {
        db.query pet_revision {
          where = $db.pet_revision.pet_id == $row.pet_id
          sort = {revision: "desc"}
          return = {type: "single"}
          output = ["owner_id", "revision", "fields", "requests"]
        } as $current
        var $request { value = $current.requests|get:$row.request_id:null }
        precondition ($request != null && $request.adopter_id == $row.adopter_id && $current.owner_id == $row.ngo_id) {
          error_type = "notfound"
          error = "Solicitacao indisponivel."
        }
        var.update $items { value = $items|push:{id: $row.request_id, pet_id: $row.pet_id, pet_name: $current.fields.name, status: $request.status, message: $request.message, revision: $current.revision, created_at: $request.created_at, updated_at: $request.updated_at} }
      }
    }

  }
  response = {data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}}
  history = 0
}
