// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
query "requests/{request_id}" verb=PATCH {
  api_group = "Adoptions"
  auth = "user"
  input {
    text request_id
    int pet_id
    int expected_revision filters=min:0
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
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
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
    var $request { value = $current.requests|get:$input.request_id:null }
    precondition ($request != null && (($actor.account_type === "ONG" && $root.owner_id == $auth.id) || ($actor.account_type === "ADOTANTE" && $request.adopter_id == $auth.id))) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }
    var $allowed { value = false }
    conditional {
      if ($actor.account_type === "ADOTANTE") {
        var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
        var.update $allowed { value = ($input.target === "CANCELADA" && ($active_statuses|some:$$ === $request.status)) }
      }
      else {
        var.update $allowed { value = (($request.status === "PENDENTE" && ($input.target === "EM_ANALISE" || $input.target === "RECUSADA")) || ($request.status === "EM_ANALISE" && ($input.target === "APROVADA" || $input.target === "RECUSADA")) || ($request.status === "APROVADA" && ($input.target === "CONCLUIDA" || $input.target === "RECUSADA"))) }
      }
    }
    precondition ($allowed) {
      error_type = "accessdenied"
      error = "Transicao nao autorizada."
    }
    precondition (($input.target != "APROVADA" && $input.target != "CONCLUIDA") || $current.fields.status == "DISPONIVEL") {
      error_type = "accessdenied"
      error = "Animal indisponivel."
    }
    var $fields { value = $current.fields }
    var $requests { value = $current.requests|set:$input.request_id:($request|set:"status":$input.target|set:"updated_at":now|set:"history":($request.history|push:{status: $input.target, changed_at: now, actor_type: $actor.account_type})) }
    conditional {
      if ($input.target === "CONCLUIDA") {
        var.update $fields { value = $fields|set:"status":"ADOTADO" }
        var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
        foreach ($requests|keys) {
          each as $key {
            var $entry { value = $requests|get:$key:null }
            conditional {
              if ($key != $input.request_id && ($active_statuses|some:$$ === $entry.status)) {
                var.update $requests { value = $requests|set:$key:($entry|set:"status":"RECUSADA"|set:"updated_at":now|set:"history":($entry.history|push:{status: "RECUSADA", changed_at: now, actor_type: "ONG"})) }
              }
            }
          }
        }
      }
    }
    var $recipient { value = $actor.account_type === "ONG" ? $request.adopter_id : $root.owner_id }
    var $notification_kind { value = $input.target === "CANCELADA" ? "SOLICITACAO_CANCELADA" : $input.target }
    var $notices { value = [{request_id: $input.request_id, recipient_id: $recipient, kind: $notification_kind}] }
    conditional {
      if ($input.target === "CONCLUIDA") {
        foreach ($current.requests|keys) {
          each as $key {
            var $entry { value = $current.requests|get:$key:null }
            var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
            conditional {
              if ($key != $input.request_id && ($active_statuses|some:$$ === $entry.status)) {
                var.update $notices { value = $notices|push:{request_id: $key, recipient_id: $entry.adopter_id, kind: "RECUSADA"} }
              }
            }
          }
        }
      }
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
        foreach ($notices) {
          each as $notice {
            db.add notification {
              data = {event_key: ("request:"|concat:$notice.request_id|concat:":"|concat:(($input.expected_revision + 1)|to_text)), recipient_id: $notice.recipient_id, kind: $notice.kind, request_id: $notice.request_id}
            } as $notification
          }
        }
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
  response = {data: {id: $input.request_id, pet_id: $input.pet_id, revision: ($input.expected_revision + 1)}}
  history = 0
}
