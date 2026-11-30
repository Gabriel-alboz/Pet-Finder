// Critical availability control, separate from common details.
query "ngo/pets/{pet_id}/availability" verb=PATCH {
  api_group = "Pets"
  auth = "user"
  input {
    int pet_id
    text status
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
    db.transaction {
      stack {
        db.get user {
          field_name = "id"
          field_value = $auth.id
          output = ["id", "account_type"]
        } as $actor
        precondition ($actor != null && $actor.account_type === "ONG") {
          error_type = "accessdenied"
          error = "Operacao nao autorizada."
        }
        db.get pet {
          field_name = "id"
          field_value = $input.pet_id
          output = ["id", "owner_id", "status"]
        } as $existing
        precondition ($existing != null && $existing.owner_id == $auth.id) {
          error_type = "notfound"
          error = "Animal indisponivel."
        }
        precondition ($existing.status != "ADOTADO") {
          error_type = "accessdenied"
          error = "Adocao concluida; estado protegido."
        }
        var $allowed_status { value = ["DISPONIVEL", "PAUSADO", "ARQUIVADO"] }
        precondition ($allowed_status|some:$$ === $input.status) {
          error_type = "inputerror"
          error = "Estado critico invalido."
        }
        db.edit pet {
          field_name = "id"
          field_value = $existing.id
          data = {status: $input.status, updated_at: now}
        } as $saved
      }
    }
  }
  response = {data: {id: $input.pet_id, status: $input.status}}
  history = 0
  guid = "5nLmfUXWc6GlEsEfKFfz7Tffz7I"
}
