// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "notifications" verb=GET {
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

    db.query notification {
      join = {receipt: {table: "notification_read_receipt", type: "left", where: $db.receipt.notification_id == $db.notification.id && $db.receipt.user_id == $auth.id}}
      eval = {read: ($db.receipt.id != null)}
      where = $db.notification.recipient_id == $auth.id
      sort = {id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.id", "items.kind", "items.conversation_id", "items.request_id", "items.created_at", "items.read"]
    } as $result

  }
  response = {data: $result}
  history = 0
  guid = "RhmSVpvcin6pEeeftZ1Z-i6fUQ8"
}
