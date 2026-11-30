// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "conversations" verb=POST {
  api_group = "Communication"
  auth = "user"
  input {
    uuid request_id
  }
  stack {
    util.set_header { value = "Cache-Control: private, no-store"
      duplicates = "replace" }
    util.set_header { value = "Vary: Authorization"
      duplicates = "append" }
    db.get user { field_name = "id"
      field_value = $auth.id
      output = ["id", "account_type"] } as $actor
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
      error_type = "accessdenied"
      error = "Operacao indisponivel."
    }

    db.get adoption_request_index { field_name = "request_id"
      field_value = $input.request_id
      output = ["pet_id", "adopter_id", "ngo_id"] } as $routing
    precondition ($routing != null && ($routing.adopter_id == $auth.id || $routing.ngo_id == $auth.id)) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }
    db.query pet_revision {
      where = $db.pet_revision.pet_id == $routing.pet_id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["owner_id", "revision", "fields", "requests"]
    } as $current
    var $request { value = $current.requests|get:$input.request_id:null }
    var $states { value = ["PENDENTE", "EM_ANALISE", "APROVADA", "CONCLUIDA"] }
    precondition ($request != null && $current.owner_id == $routing.ngo_id && $request.adopter_id == $routing.adopter_id && ($states|some:$$ === $request.status)) {
      error_type = "accessdenied"
      error = "Conversa indisponivel."
    }
    db.get conversation { field_name = "request_id"
      field_value = $input.request_id
      output = ["id"] } as $existing
    var $conversation_id { value = $existing == null ? 0 : $existing.id }
    conditional {
      if ($existing == null) {
        precondition ($current.revision < 200) { error_type = "inputerror"
          error = "Limite de novas alteracoes atingido; solicitacoes existentes continuam disponiveis." }
        try_catch {
          try {
            db.transaction {
              stack {
                db.add pet_revision { data = {pet_id: $routing.pet_id, owner_id: $routing.ngo_id, actor_id: $auth.id, revision: ($current.revision + 1), created_at: now, fields: $current.fields, requests: $current.requests} } as $accepted
                db.add conversation { data = {request_id: $input.request_id, adopter_id: $routing.adopter_id, ngo_id: $routing.ngo_id, pet_name: $current.fields.name} } as $created
                db.add conversation_participant { data = {conversation_id: $created.id, user_id: $routing.adopter_id} } as $p1
                db.add conversation_participant { data = {conversation_id: $created.id, user_id: $routing.ngo_id} } as $p2
                var.update $conversation_id { value = $created.id }
              }
            }
          }
          catch {
            throw { name = "inputerror"
              value = "Nao foi possivel confirmar; consulte as conversas antes de repetir." }
          }
        }
      }
    }

  }
  response = {data: {id: $conversation_id}}
  history = 0
}
