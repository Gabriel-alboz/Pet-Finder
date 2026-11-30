// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "conversations/{conversation_id}/messages" verb=GET {
  api_group = "Communication"
  auth = "user"
  input {
    int conversation_id
    int before_id?=0 filters=min:0
    int after_id?=0 filters=min:0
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

    precondition ($input.before_id == 0 || $input.after_id == 0) {
      error_type = "inputerror"
      error = "Cursor invalido."
    }
    var $before { value = $input.before_id == 0 ? null : $input.before_id }
    var $after { value = $input.after_id == 0 ? null : $input.after_id }
    var $items { value = [] }
    conditional {
      if ($input.after_id > 0) {
        db.query message {
          where = $db.message.conversation_id == $input.conversation_id && $db.message.id > $input.after_id
          sort = {id: "asc"}
          return = {type: "list", paging: {page: 1, per_page: 20, totals: false}}
          output = ["items.id", "items.sender_id", "items.content", "items.created_at"]
        } as $forward
        var.update $items { value = $forward.items }
      }
      else {
        db.query message {
          where = $db.message.conversation_id == $input.conversation_id && $db.message.id <? $before
          sort = {id: "desc"}
          return = {type: "list", paging: {page: 1, per_page: 20, totals: false}}
          output = ["items.id", "items.sender_id", "items.content", "items.created_at"]
        } as $backward
        var.update $items { value = $backward.items|reverse }
      }
    }

  }
  response = {data: {items: $items}}
  history = 0
  guid = "EeDcovzXF2ZI_UeDR-w2IIcuC6I"
}
