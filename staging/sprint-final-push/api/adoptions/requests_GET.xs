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
    db.query adoption_request {
      where = ($actor.account_type == "ADOTANTE" && $db.adoption_request.adopter_id == $auth.id) || ($actor.account_type == "ONG" && $db.adoption_request.ngo_id == $auth.id)
      sort = {created_at: "desc", id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.request_id", "items.pet_id", "items.status", "items.message", "items.created_at", "items.updated_at"]
    } as $request_page
    var $items { value = [] }
    foreach ($request_page.items) {
      each as $row {
        db.get pet {
          field_name = "id"
          field_value = $row.pet_id
          output = ["id", "name"]
        } as $pet
        conditional {
          if ($pet != null) {
            var.update $items { value = $items|push:{id: $row.request_id, pet_id: $row.pet_id, pet_name: $pet.name, status: $row.status, message: $row.message, revision: 0, created_at: $row.created_at, updated_at: $row.updated_at} }
          }
        }
      }
    }
  }
  response = {data: {items: $items, curPage: $request_page.curPage, nextPage: $request_page.nextPage, itemsTotal: $request_page.itemsTotal}}
  history = 0
  guid = "VsefJNOvCzkJlAoGKNUKrXbLxso"
}
