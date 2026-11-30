// Read-only diagnostic candidate; outputs only a fixed stage and a count.
query "diagnostics/requests" verb=GET {
  api_group = "Adoptions"
  auth = "user"
  input {}
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    var $stage { value = "ator" }
    var $failed { value = false }
    var $count { value = 0 }
    var $request_page { value = null }
    try_catch {
      try {
        db.get user {
          field_name = "id"
          field_value = $auth.id
          output = ["id", "account_type"]
        } as $actor
        precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
          error_type = "accessdenied"
          error = "Operacao indisponivel."
        }
        var.update $stage { value = "consulta" }
        conditional {
          if ($actor.account_type === "ADOTANTE") {
            db.query adoption_request {
              where = $db.adoption_request.adopter_id == $auth.id
              sort = {created_at: "desc", id: "desc"}
              return = {type: "list", paging: {page: 1, per_page: 20, totals: true}}
              output = ["curPage", "nextPage", "itemsTotal", "items.pet_id"]
            } as $adopter_page
            var.update $request_page { value = $adopter_page }
          }
          else {
            db.query adoption_request {
              where = $db.adoption_request.ngo_id == $auth.id
              sort = {created_at: "desc", id: "desc"}
              return = {type: "list", paging: {page: 1, per_page: 20, totals: true}}
              output = ["curPage", "nextPage", "itemsTotal", "items.pet_id"]
            } as $ngo_page
            var.update $request_page { value = $ngo_page }
          }
        }
        var.update $stage { value = "itens" }
        foreach ($request_page.items) {
          each as $row {
            var.update $stage { value = "pet" }
            db.get pet {
              field_name = "id"
              field_value = $row.pet_id
              output = ["id"]
            } as $related_pet
            var.update $count { value = $count + 1 }
          }
        }
        var.update $stage { value = "concluido" }
      }
      catch {
        var.update $failed { value = true }
      }
    }
  }
  response = {data: {stage: $stage, failed: $failed, count: $count}}
  history = 0
}
