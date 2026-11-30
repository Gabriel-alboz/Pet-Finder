// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "conversations/{conversation_id}/messages" verb=POST {
  api_group = "Communication"
  auth = "user"
  input {
    int conversation_id
    uuid client_id
    text content filters=trim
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

    db.get conversation { field_name = "id"
      field_value = $input.conversation_id
      output = ["id", "adopter_id", "ngo_id", "request_id", "pet_name"] } as $conversation
    precondition ($conversation != null && ($conversation.adopter_id == $auth.id || $conversation.ngo_id == $auth.id)) {
      error_type = "notfound"
      error = "Conversa indisponivel."
    }

    precondition (($input.content|strlen) > 0 && ($input.content|strlen) <= 2000) {
      error_type = "inputerror"
      error = "Mensagem invalida."
    }
    db.query message {
      where = $db.message.conversation_id == $input.conversation_id && $db.message.sender_id == $auth.id && $db.message.client_id == $input.client_id
      return = {type: "single"}
      output = ["id", "content"]
    } as $existing
    var $message_id { value = $existing == null ? 0 : $existing.id }
    conditional {
      if ($existing != null) {
        precondition ($existing.content === $input.content) { error_type = "inputerror"
          error = "Identificador ja utilizado." }
      }
      else {
        db.query message {
          where = $db.message.conversation_id == $input.conversation_id
          sort = {sequence: "desc"}
          return = {type: "single"}
          output = ["sequence"]
        } as $last_message
        var $sequence { value = $last_message == null ? 1 : ($last_message.sequence + 1) }
        precondition ($sequence <= 1000) { error_type = "inputerror"
          error = "Conversa atingiu o limite de mensagens." }
        var $recipient { value = $conversation.adopter_id == $auth.id ? $conversation.ngo_id : $conversation.adopter_id }
        var $event_key { value = "message:"|concat:($input.conversation_id|to_text)|concat:":"|concat:($auth.id|to_text)|concat:":"|concat:$input.client_id }
        try_catch {
          try {
            db.transaction {
              stack {
                db.add message { data = {conversation_id: $input.conversation_id, sender_id: $auth.id, client_id: $input.client_id, sequence: $sequence, content: $input.content} } as $created
                db.add notification { data = {event_key: $event_key, recipient_id: $recipient, kind: "NOVA_MENSAGEM", conversation_id: $input.conversation_id} } as $notification
                var.update $message_id { value = $created.id }
              }
            }
          }
          catch {
            throw { name = "inputerror"
            value = "Nao foi possivel confirmar; consulte o historico antes de repetir." }
          }
        }
      }
    }

  }
  response = {data: {id: $message_id}}
  history = 0
  guid = "oV8KG2sBL4I-JSnasAq3MK_GJeA"
}
