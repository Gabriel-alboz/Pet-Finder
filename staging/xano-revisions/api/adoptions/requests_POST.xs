// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
query "pets/{pet_id}/requests" verb=POST {
  api_group = "Adoptions"
  auth = "user"
  input {
    int pet_id
    int expected_revision filters=min:0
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
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    precondition ($actor.account_type === "ADOTANTE") {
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
    precondition ($current.revision == $input.expected_revision) {
      error_type = "inputerror"
      error = "Animal alterado; consulte novamente."
    }
    precondition ($root.owner_id != $auth.id && $current.fields.status == "DISPONIVEL") {
      error_type = "accessdenied"
      error = "Solicitacao indisponivel."
    }
    precondition (($input.message|strlen) > 0 && ($input.message|strlen) <= 1000) {
      error_type = "inputerror"
      error = "Confira a apresentacao."
    }
    var $active { value = false }
    var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
    foreach ($current.requests|values) {
      each as $entry {
        conditional {
          if ($entry.adopter_id == $auth.id && ($active_statuses|some:$$ === $entry.status)) {
            var.update $active { value = true }
          }
        }
      }
    }
    precondition (!$active && ($current.requests|keys|count) < 100) {
      error_type = "accessdenied"
      error = "Solicitacao indisponivel."
    }
    security.create_uuid as $request_id
    var $fields { value = $current.fields }
    var $requests { value = $current.requests|set:$request_id:{adopter_id: $auth.id, status: "PENDENTE", message: $input.message, created_at: now, updated_at: now, history: [{status: "PENDENTE", changed_at: now, actor_type: "ADOTANTE"}]} }
    precondition ($current.revision < 200) {
      error_type = "inputerror"
      error = "Limite de novas alteracoes atingido; solicitacoes existentes continuam disponiveis."
    }
    try_catch {
      try {
        db.transaction {
          stack {
        db.add pet_revision {
          data = {pet_id: $input.pet_id, owner_id: $root.owner_id, actor_id: $auth.id,
            revision: ($input.expected_revision + 1), created_at: now,
            fields: $fields, requests: $requests}
        } as $accepted
        db.add adoption_request_index {
          data = {request_id: $request_id, pet_id: $input.pet_id, adopter_id: $auth.id, ngo_id: $root.owner_id, created_at: now}
        } as $routing
        db.add notification {
          data = {event_key: ("request:"|concat:$request_id|concat:":"|concat:(($input.expected_revision + 1)|to_text)), recipient_id: $root.owner_id, kind: "NOVA_SOLICITACAO", request_id: $request_id}
        } as $notice
          }
        }
      }
      catch {
        throw {
          name = "inputerror"
          value = "Nao foi possivel aceitar a alteracao. Consulte novamente."
        }
      }
    }

  }
  response = {data: {id: $request_id, pet_id: $input.pet_id, revision: ($input.expected_revision + 1)}}
  history = 0
}
