// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "conversations/{conversation_id}/read" verb=POST {
  api_group = "Communication"
  auth = "user"
  input {
    int conversation_id
    int message_id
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

    db.get message { field_name = "id"
      field_value = $input.message_id
      output = ["conversation_id"] } as $message
    precondition ($message != null && $message.conversation_id == $input.conversation_id) {
      error_type = "notfound"
      error = "Mensagem indisponivel."
    }
    db.query message_read_receipt {
      where = $db.message_read_receipt.conversation_id == $input.conversation_id && $db.message_read_receipt.user_id == $auth.id
      sort = {message_id: "desc"}
      return = {type: "single"}
      output = ["message_id"]
    } as $last
    conditional {
      if ($last == null || $last.message_id < $input.message_id) {
        try_catch {
          try {
            db.add message_read_receipt { data = {conversation_id: $input.conversation_id, user_id: $auth.id, message_id: $input.message_id} } as $receipt
          }
          catch {
            db.query message_read_receipt {
              where = $db.message_read_receipt.conversation_id == $input.conversation_id && $db.message_read_receipt.user_id == $auth.id
              sort = {message_id: "desc"}
              return = {type: "single"}
              output = ["message_id"]
            } as $confirmed
            precondition ($confirmed != null && $confirmed.message_id >= $input.message_id) {
              error_type = "inputerror"
              error = "Nao foi possivel confirmar a leitura."
            }
          }
        }
      }
    }

  }
  response = {data: {read: true}}
  history = 0
  guid = "wfiZUJ9q-1rRLEt7DdgfgLdJLCI"
}
