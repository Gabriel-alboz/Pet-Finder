// Conventional conversation from an adoption request.
query "conversations" verb=POST {
  api_group = "Communication"
  auth = "user"
  input {
    uuid request_id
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
      error = "Operacao indisponivel."
    }
    db.get adoption_request {
      field_name = "request_id"
      field_value = $input.request_id
      output = ["request_id", "adopter_id", "ngo_id", "pet_id", "status"]
    } as $routing
    precondition ($routing != null && ($routing.adopter_id == $auth.id || $routing.ngo_id == $auth.id)) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }
    var $states { value = ["PENDENTE", "EM_ANALISE", "APROVADA", "CONCLUIDA"] }
    precondition ($states|some:$$ === $routing.status) {
      error_type = "accessdenied"
      error = "Conversa indisponivel."
    }
    db.get pet {
      field_name = "id"
      field_value = $routing.pet_id
      output = ["id", "name"]
    } as $pet
    precondition ($pet != null) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    db.get conversation {
      field_name = "request_id"
      field_value = $input.request_id
      output = ["id"]
    } as $existing
    var $conversation_id { value = $existing == null ? 0 : $existing.id }
    conditional {
      if ($existing == null) {
        try_catch {
          try {
            db.transaction {
              stack {
                db.add conversation {
                  data = {request_id: $input.request_id, adopter_id: $routing.adopter_id, ngo_id: $routing.ngo_id, pet_name: $pet.name}
                } as $created
                db.add conversation_participant {
                  data = {conversation_id: $created.id, user_id: $routing.adopter_id}
                } as $p1
                db.add conversation_participant {
                  data = {conversation_id: $created.id, user_id: $routing.ngo_id}
                } as $p2
                var.update $conversation_id { value = $created.id }
              }
            }
          }
          catch {
            throw {
              name = "inputerror"
              value = "Nao foi possivel confirmar; consulte as conversas antes de repetir."
            }
          }
        }
      }
    }
  }
  response = {data: {id: $conversation_id}}
  history = 0
  guid = "XAPXXc5EHg3MRqeEicG_uGLy-DM"
}
