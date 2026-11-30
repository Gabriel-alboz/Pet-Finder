// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "conversations" verb=GET {
  api_group = "Communication"
  auth = "user"
  input {
    int page?=1 filters=min:1
    int per_page?=20 filters=min:1|max:20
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

    db.query conversation {
      where = $db.conversation.adopter_id == $auth.id || $db.conversation.ngo_id == $auth.id
      sort = {id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.id", "items.pet_name", "items.created_at", "items.adopter_id", "items.ngo_id"]
    } as $result
    var $items { value = [] }
    foreach ($result.items) {
      each as $row {
        var $counterparty { value = $row.adopter_id == $auth.id ? $row.ngo_id : $row.adopter_id }
        db.get user { field_name = "id"
          field_value = $counterparty
          output = ["name"] } as $participant
        var $display_name { value = $participant == null ? "" : $participant.name }
        conditional {
          if (!(($display_name|is_text))) {
            var.update $display_name { value = "" }
          }
        }
        conditional {
          if (($display_name|strlen) > 200 || ("/(?<![0-9])(?:[0-9]{14}|[0-9]{11}|[0-9]{3}[.][0-9]{3}[.][0-9]{3}-[0-9]{2}|[0-9]{2}[.][0-9]{3}[.][0-9]{3}.[0-9]{4}-[0-9]{2})(?![0-9])/"|regex_matches:$display_name)) {
            var.update $display_name { value = "" }
          }
        }
        db.query message_read_receipt {
          where = $db.message_read_receipt.conversation_id == $row.id && $db.message_read_receipt.user_id == $auth.id
          sort = {message_id: "desc"}
          return = {type: "single"}
          output = ["message_id"]
        } as $last_read
        var $cursor { value = $last_read == null ? 0 : $last_read.message_id }
        db.query message {
          where = $db.message.conversation_id == $row.id && $db.message.sender_id != $auth.id && $db.message.id > $cursor
          return = {type: "count"}
        } as $unread
        var.update $items { value = $items|push:{id: $row.id, pet_name: $row.pet_name, created_at: $row.created_at, unread_count: $unread, participant_name: $display_name} }
      }
    }

  }
  response = {data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}}
  history = 0
  guid = "TyPPhZKBUYo0-23EOWwlRERP80c"
}
