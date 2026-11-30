// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "conversations/{conversation_id}/unread" verb=GET {
  api_group = "Communication"
  auth = "user"
  input {
    int conversation_id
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

    db.query message_read_receipt {
      where = $db.message_read_receipt.conversation_id == $input.conversation_id && $db.message_read_receipt.user_id == $auth.id
      sort = {message_id: "desc"}
      return = {type: "single"}
      output = ["message_id"]
    } as $last
    var $cursor { value = $last == null ? 0 : $last.message_id }
    db.query message {
      where = $db.message.conversation_id == $input.conversation_id && $db.message.sender_id != $auth.id && $db.message.id > $cursor
      return = {type: "count"}
    } as $count

  }
  response = {data: {count: $count}}
  history = 0
  guid = "iYVFZWAKoI1dVc0Dq-SrumCt5gQ"
}
