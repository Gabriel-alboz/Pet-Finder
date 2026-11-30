// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.
query "notifications/{notification_id}/read" verb=POST {
  api_group = "Communication"
  auth = "user"
  input {
    int notification_id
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

    db.get notification { field_name = "id"
      field_value = $input.notification_id
      output = ["recipient_id"] } as $notification
    precondition ($notification != null && $notification.recipient_id == $auth.id) { error_type = "notfound"
      error = "Notificacao indisponivel." }
    db.query notification_read_receipt {
      where = $db.notification_read_receipt.notification_id == $input.notification_id && $db.notification_read_receipt.user_id == $auth.id
      return = {type: "single"}
      output = ["id"]
    } as $existing
    conditional {
      if ($existing == null) {
        try_catch {
          try {
            db.add notification_read_receipt { data = {notification_id: $input.notification_id, user_id: $auth.id} } as $read
          }
          catch {
            db.query notification_read_receipt {
              where = $db.notification_read_receipt.notification_id == $input.notification_id && $db.notification_read_receipt.user_id == $auth.id
              return = {type: "single"}
              output = ["id"]
            } as $confirmed
            precondition ($confirmed != null) { error_type = "inputerror"
              error = "Nao foi possivel confirmar a leitura." }
          }
        }
      }
    }

  }
  response = {data: {read: true}}
  history = 0
  guid = "fu3DZSm5ulbpiJJbCIvDBl14VX0"
}
