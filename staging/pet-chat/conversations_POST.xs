// Conventional conversation from an adoption request.
query "conversations" verb=POST {
  api_group = "Communication"
  auth = "user"
  input {
    uuid? request_id?
    int? pet_id?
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
    precondition (($input.request_id == null) != ($input.pet_id == null)) {
      error_type = "inputerror"
      error = "Informe uma origem da conversa."
    }
    var $routing { value = null }
    conditional {
      if ($input.request_id != null) {
        db.get adoption_request {
          field_name = "request_id"
          field_value = $input.request_id
          output = ["request_id", "adopter_id", "ngo_id", "pet_id", "status"]
        } as $request
        precondition ($request != null && ($request.adopter_id == $auth.id || $request.ngo_id == $auth.id)) {
          error_type = "notfound"
          error = "Solicitacao indisponivel."
        }
        var $states { value = ["PENDENTE", "EM_ANALISE", "APROVADA", "CONCLUIDA"] }
        precondition ($states|some:$$ === $request.status) {
          error_type = "accessdenied"
          error = "Conversa indisponivel."
        }
        var.update $routing { value = $request }
      }
      else {
        precondition ($actor.account_type == "ADOTANTE" && $input.pet_id > 0) {
          error_type = "accessdenied"
          error = "Conversa indisponivel."
        }
        db.get pet {
          field_name = "id"
          field_value = $input.pet_id
          output = ["id", "owner_id", "status"]
        } as $selected
        precondition ($selected != null && $selected.status == "DISPONIVEL") {
          error_type = "notfound"
          error = "Animal indisponivel."
        }
        db.get user {
          field_name = "id"
          field_value = $selected.owner_id
          output = ["id", "account_type"]
        } as $owner
        precondition ($owner != null && $owner.account_type == "ONG") {
          error_type = "notfound"
          error = "Organizacao indisponivel."
        }
        db.query adoption_request {
          where = $db.adoption_request.adopter_id == $auth.id && $db.adoption_request.pet_id == $selected.id && $db.adoption_request.ngo_id == $owner.id
          return = {type: "single"}
          output = ["request_id"]
        } as $prior
        var.update $routing {
          value = {request_id: ($prior == null ? null : $prior.request_id), adopter_id: $auth.id, ngo_id: $owner.id, pet_id: $selected.id}
        }
      }
    }
    db.get pet {
      field_name = "id"
      field_value = $routing.pet_id
      output = ["id", "owner_id", "name"]
    } as $pet
    precondition ($pet != null && $pet.owner_id == $routing.ngo_id) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    db.query conversation {
      where = $db.conversation.adopter_id == $routing.adopter_id && $db.conversation.ngo_id == $routing.ngo_id && $db.conversation.pet_id == $routing.pet_id
      return = {type: "single"}
      output = ["id"]
    } as $existing
    var $conversation_id { value = $existing == null ? 0 : $existing.id }
    conditional {
      if ($conversation_id == 0 && $routing.request_id != null) {
        db.get conversation {
          field_name = "request_id"
          field_value = $routing.request_id
          output = ["id", "adopter_id", "ngo_id"]
        } as $legacy
        conditional {
          if ($legacy != null && $legacy.adopter_id == $routing.adopter_id && $legacy.ngo_id == $routing.ngo_id) {
            var.update $conversation_id { value = $legacy.id }
          }
        }
      }
    }
    conditional {
      if ($conversation_id == 0) {
        try_catch {
          try {
            db.transaction {
              stack {
                db.add conversation {
                  data = {request_id: $routing.request_id, pet_id: $routing.pet_id, adopter_id: $routing.adopter_id, ngo_id: $routing.ngo_id, pet_name: $pet.name}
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
            db.query conversation {
              where = $db.conversation.adopter_id == $routing.adopter_id && $db.conversation.ngo_id == $routing.ngo_id && $db.conversation.pet_id == $routing.pet_id
              return = {type: "single"}
              output = ["id"]
            } as $confirmed
            precondition ($confirmed != null) {
              error_type = "inputerror"
              error = "Nao foi possivel confirmar; consulte as conversas antes de repetir."
            }
            var.update $conversation_id { value = $confirmed.id }
          }
        }
      }
    }
  }
  response = {data: {id: $conversation_id}}
  history = 0
  guid = "XAPXXc5EHg3MRqeEicG_uGLy-DM"
}
