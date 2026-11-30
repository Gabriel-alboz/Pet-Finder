// LOCAL BATCH E ONLY. No remote migration.
table message {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    int conversation_id { table = "conversation" }
    int sender_id { table = "user" }
    uuid client_id
    int sequence filters=min:1|max:1000
    text content
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "sender_id"}, {name: "client_id"}]}
    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "sequence"}]}
    {type: "btree", field: [{name: "conversation_id"}, {name: "id", op: "desc"}]}
  ]
  guid = "LL1ibE8PohK8wAjyOIadO1TRqz4"
}
