// Conventional adoption request.
query "pets/{pet_id}/requests" verb=POST {
  api_group = "Adoptions"
  auth = "user"
  input {
    int pet_id
    text message filters=trim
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
    precondition ($actor != null && $actor.account_type === "ADOTANTE") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id", "status"]
    } as $pet
    precondition ($pet != null && $pet.owner_id != $auth.id && $pet.status === "DISPONIVEL") {
      error_type = "accessdenied"
      error = "Solicitacao indisponivel."
    }
    precondition (($input.message|strlen) > 0 && ($input.message|strlen) <= 1000) {
      error_type = "inputerror"
      error = "Confira a mensagem."
    }
    db.query adoption_request {
      where = $db.adoption_request.adopter_id == $auth.id && $db.adoption_request.pet_id == $input.pet_id
      return = {type: "single"}
      output = ["id"]
    } as $duplicate
    precondition ($duplicate == null) {
      error_type = "inputerror"
      error = "Solicitacao ja existente."
    }
    security.create_uuid as $request_id
    db.transaction {
      stack {
        db.add adoption_request {
          data = {request_id: $request_id, adopter_id: $auth.id, ngo_id: $pet.owner_id, pet_id: $input.pet_id, message: $input.message, status: "PENDENTE", created_at: now, updated_at: now}
        } as $created
        db.add adoption_request_history {
          data = {request_id: $request_id, status: "PENDENTE", actor_type: "ADOTANTE", changed_at: now}
        } as $history
        db.add notification {
          data = {event_key: ("request:"|concat:$request_id), recipient_id: $pet.owner_id, kind: "NOVA_SOLICITACAO", request_id: $request_id}
        } as $notice
      }
    }
  }
  response = {data: {id: $request_id, pet_id: $input.pet_id, revision: 0}}
  history = 0
  guid = "MM4O1K_RdnzAFAoTFvslOuF6-fc"
}
