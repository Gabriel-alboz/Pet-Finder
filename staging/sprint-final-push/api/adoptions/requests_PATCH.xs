query "requests/{request_id}" verb=PATCH {
  api_group = "Adoptions"
  auth = "user"
  input {
    uuid request_id
    int pet_id
    text target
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
      output = ["id", "adopter_id", "ngo_id", "pet_id", "status"]
    } as $request
    precondition ($request != null && $request.pet_id == $input.pet_id) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }
    precondition (($actor.account_type === "ADOTANTE" && $request.adopter_id == $auth.id) || ($actor.account_type === "ONG" && $request.ngo_id == $auth.id)) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }
    var $allowed { value = false }
    conditional {
      if ($actor.account_type === "ADOTANTE") {
        var $active { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
        var.update $allowed { value = $input.target === "CANCELADA" && ($active|some:$$ === $request.status) }
      }
      else {
        var.update $allowed { value = (($request.status === "PENDENTE" && ($input.target === "EM_ANALISE" || $input.target === "RECUSADA")) || ($request.status === "EM_ANALISE" && ($input.target === "APROVADA" || $input.target === "RECUSADA")) || ($request.status === "APROVADA" && ($input.target === "CONCLUIDA" || $input.target === "RECUSADA"))) }
      }
    }
    precondition ($allowed) {
      error_type = "accessdenied"
      error = "Transicao nao autorizada."
    }
    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id", "status"]
    } as $pet
    precondition ($pet != null && $pet.owner_id == $request.ngo_id) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    conditional {
      if ($input.target === "CONCLUIDA") {
        precondition ($pet.status === "DISPONIVEL") {
          error_type = "accessdenied"
          error = "Animal indisponivel."
        }
        db.query adoption_completed {
          where = $db.adoption_completed.pet_id == $input.pet_id
          return = {type: "single"}
          output = ["id"]
        } as $completed
        precondition ($completed == null) {
          error_type = "accessdenied"
          error = "Adocao ja concluida."
        }
      }
    }
    var $recipient { value = $actor.account_type === "ONG" ? $request.adopter_id : $request.ngo_id }
    var $kind { value = $input.target === "CANCELADA" ? "SOLICITACAO_CANCELADA" : $input.target }
    db.transaction {
      stack {
        db.edit adoption_request {
          field_name = "id"
          field_value = $request.id
          data = {status: $input.target, updated_at: now}
        } as $updated
        db.add adoption_request_history {
          data = {request_id: $input.request_id, status: $input.target, actor_type: $actor.account_type, changed_at: now}
        } as $history
        conditional {
          if ($input.target === "CONCLUIDA") {
            db.add adoption_completed {
              data = {pet_id: $input.pet_id, adopter_id: $request.adopter_id, ngo_id: $request.ngo_id, request_id: $input.request_id, completed_at: now}
            } as $done
            db.edit pet {
              field_name = "id"
              field_value = $input.pet_id
              data = {status: "ADOTADO", updated_at: now}
            } as $adopted
          }
        }
        db.add notification {
          data = {event_key: ("request:"|concat:$input.request_id|concat:":"|concat:$input.target), recipient_id: $recipient, kind: $kind, request_id: $input.request_id}
        } as $notice
      }
    }
  }
  response = {data: {id: $input.request_id, pet_id: $input.pet_id, revision: 0}}
  history = 0
  guid = "jqoLg9MoIKSq3ykQRpyJZH2gO8g"
}
