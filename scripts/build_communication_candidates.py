"""Generate batch E review sources locally. Never contacts Xano."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "staging/xano-communication"
DOCUMENT_REGEX = "/(?<![0-9])(?:[0-9]{14}|[0-9]{11}|[0-9]{3}[.][0-9]{3}[.][0-9]{3}-[0-9]{2}|[0-9]{2}[.][0-9]{3}[.][0-9]{3}.[0-9]{4}-[0-9]{2})(?![0-9])/"
HEAD = '''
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
'''
PARTY = '''
    db.get conversation { field_name = "id"
      field_value = $input.conversation_id
      output = ["id", "adopter_id", "ngo_id", "request_id", "pet_name"] } as $conversation
    precondition ($conversation != null && ($conversation.adopter_id == $auth.id || $conversation.ngo_id == $auth.id)) {
      error_type = "notfound"
      error = "Conversa indisponivel."
    }
'''
PAGE = 'int page?=1 filters=min:1\n    int per_page?=20 filters=min:1|max:20'


def api(name, verb, inputs, stack, response):
    path = ROOT / "api/communication" / (name.replace("/", "_").replace("{", "").replace("}", "") + "_" + verb + ".xs")
    path.parent.mkdir(parents=True, exist_ok=True)
    source = f'// LOCAL BATCH E ONLY; requires approval and synthetic runtime tests.\nquery "{name}" verb={verb} {{\n  api_group = "Communication"\n  auth = "user"\n  input {{\n    {inputs}\n  }}\n  stack {{{HEAD}{stack}\n  }}\n  response = {response}\n  history = 0\n}}\n'
    path.write_text(source.replace("__DOCUMENT_PATTERN__", DOCUMENT_REGEX), encoding="utf-8")


def table(name, fields, indexes):
    path = ROOT / "table" / (name + ".xs")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'// LOCAL BATCH E ONLY. No remote migration.\ntable {name} {{\n  auth = false\n  schema {{\n    int id\n    timestamp created_at?=now\n{fields}\n  }}\n  index = [\n    {{type: "primary", field: [{{name: "id"}}]}}\n{indexes}\n  ]\n}}\n', encoding="utf-8")


def main():
    table("conversation", '''    uuid request_id
    int adopter_id { table = "user" }
    int ngo_id { table = "user" }
    text pet_name''', '''    {type: "btree|unique", field: [{name: "request_id"}]}
    {type: "btree", field: [{name: "adopter_id"}, {name: "id", op: "desc"}]}
    {type: "btree", field: [{name: "ngo_id"}, {name: "id", op: "desc"}]}''')
    table("conversation_participant", '''    int conversation_id { table = "conversation" }
    int user_id { table = "user" }''', '    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "user_id"}]}')
    table("message", '''    int conversation_id { table = "conversation" }
    int sender_id { table = "user" }
    uuid client_id
    int sequence filters=min:1|max:1000
    text content''', '''    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "sender_id"}, {name: "client_id"}]}
    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "sequence"}]}
    {type: "btree", field: [{name: "conversation_id"}, {name: "id", op: "desc"}]}''')
    table("message_read_receipt", '''    int conversation_id { table = "conversation" }
    int user_id { table = "user" }
    int message_id { table = "message" }''', '    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "user_id"}, {name: "message_id", op: "desc"}]}')
    table("notification", '''    text event_key
    int recipient_id { table = "user" }
    text kind
    int conversation_id?
    uuid request_id?''', '''    {type: "btree|unique", field: [{name: "event_key"}]}
    {type: "btree", field: [{name: "recipient_id"}, {name: "id", op: "desc"}]}''')
    table("notification_read_receipt", '''    int notification_id { table = "notification" }
    int user_id { table = "user" }''', '    {type: "btree|unique", field: [{name: "notification_id"}, {name: "user_id"}]}')
    api("conversations", "GET", PAGE, '''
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
          if (($display_name|strlen) > 200 || ("__DOCUMENT_PATTERN__"|regex_matches:$display_name)) {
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
''', '{data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}}')
    api("conversations", "POST", 'uuid request_id', '''
    db.get adoption_request_index { field_name = "request_id"
      field_value = $input.request_id
      output = ["pet_id", "adopter_id", "ngo_id"] } as $routing
    precondition ($routing != null && ($routing.adopter_id == $auth.id || $routing.ngo_id == $auth.id)) {
      error_type = "notfound"
      error = "Solicitacao indisponivel."
    }
    db.query pet_revision {
      where = $db.pet_revision.pet_id == $routing.pet_id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["owner_id", "revision", "fields", "requests"]
    } as $current
    var $request { value = $current.requests|get:$input.request_id:null }
    var $states { value = ["PENDENTE", "EM_ANALISE", "APROVADA", "CONCLUIDA"] }
    precondition ($request != null && $current.owner_id == $routing.ngo_id && $request.adopter_id == $routing.adopter_id && ($states|some:$$ === $request.status)) {
      error_type = "accessdenied"
      error = "Conversa indisponivel."
    }
    db.get conversation { field_name = "request_id"
      field_value = $input.request_id
      output = ["id"] } as $existing
    var $conversation_id { value = $existing == null ? 0 : $existing.id }
    conditional {
      if ($existing == null) {
        precondition ($current.revision < 200) { error_type = "inputerror"
          error = "Limite de novas alteracoes atingido; solicitacoes existentes continuam disponiveis." }
        try_catch {
          try {
            db.transaction {
              stack {
                db.add pet_revision { data = {pet_id: $routing.pet_id, owner_id: $routing.ngo_id, actor_id: $auth.id, revision: ($current.revision + 1), created_at: now, fields: $current.fields, requests: $current.requests} } as $accepted
                db.add conversation { data = {request_id: $input.request_id, adopter_id: $routing.adopter_id, ngo_id: $routing.ngo_id, pet_name: $current.fields.name} } as $created
                db.add conversation_participant { data = {conversation_id: $created.id, user_id: $routing.adopter_id} } as $p1
                db.add conversation_participant { data = {conversation_id: $created.id, user_id: $routing.ngo_id} } as $p2
                var.update $conversation_id { value = $created.id }
              }
            }
          }
          catch {
            throw { name = "inputerror"
              value = "Nao foi possivel confirmar; consulte as conversas antes de repetir." }
          }
        }
      }
    }
''', '{data: {id: $conversation_id}}')
    api("conversations/{conversation_id}/messages", "GET", 'int conversation_id\n    int before_id?=0 filters=min:0\n    int after_id?=0 filters=min:0', PARTY + '''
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
''', '{data: {items: $items}}')
    api("conversations/{conversation_id}/messages", "POST", 'int conversation_id\n    uuid client_id\n    text content filters=trim', PARTY + '''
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
''', '{data: {id: $message_id}}')
    api("conversations/{conversation_id}/read", "POST", 'int conversation_id\n    int message_id', PARTY + '''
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
''', '{data: {read: true}}')
    api("conversations/{conversation_id}/unread", "GET", 'int conversation_id', PARTY + '''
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
''', '{data: {count: $count}}')
    api("notifications", "GET", PAGE, '''
    db.query notification {
      join = {receipt: {table: "notification_read_receipt", type: "left", where: $db.receipt.notification_id == $db.notification.id && $db.receipt.user_id == $auth.id}}
      eval = {read: ($db.receipt.id != null)}
      where = $db.notification.recipient_id == $auth.id
      sort = {id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.id", "items.kind", "items.conversation_id", "items.request_id", "items.created_at", "items.read"]
    } as $result
''', '{data: $result}')
    api("notifications/{notification_id}/read", "POST", 'int notification_id', '''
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
''', '{data: {read: true}}')
    api("notifications/unread", "GET", '', '''
    db.query notification {
      join = {receipt: {table: "notification_read_receipt", type: "left", where: $db.receipt.notification_id == $db.notification.id && $db.receipt.user_id == $auth.id}}
      where = $db.notification.recipient_id == $auth.id && $db.receipt.id == null
      return = {type: "count"}
    } as $count
''', '{data: {count: $count}}')
    (ROOT / "api/communication/communication.xs").write_text('api_group Communication {\n  swagger = {active: false}\n}\n', encoding="utf-8")
    print("Batch E candidates generated locally; no publication.")


if __name__ == "__main__":
    main()
