// LOCAL BATCH E ONLY. No remote migration.
table message_read_receipt {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    int conversation_id { table = "conversation" }
    int user_id { table = "user" }
    int message_id { table = "message" }
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "user_id"}, {name: "message_id", op: "desc"}]}
  ]
  guid = "B3h71YUXMD7cAlul3si3Mnz16sQ"
}
