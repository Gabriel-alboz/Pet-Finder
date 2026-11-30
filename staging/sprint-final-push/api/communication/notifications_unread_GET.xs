// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "notifications/unread" verb=GET {
  api_group = "Communication"
  auth = "user"
  input {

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
      where = $db.notification.recipient_id == $auth.id && $db.receipt.id == null
      return = {type: "count"}
    } as $count

  }
  response = {data: {count: $count}}
  history = 0
  guid = "xwD-dXr2ahzPu76Zc9OYH48-QW0"
}
