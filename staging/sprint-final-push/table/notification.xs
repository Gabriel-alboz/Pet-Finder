// LOCAL BATCH E ONLY. No remote migration.
table notification {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    text event_key
    int recipient_id { table = "user" }
    text kind
    int conversation_id?
    uuid? request_id?
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "event_key"}]}
    {type: "btree", field: [{name: "recipient_id"}, {name: "id", op: "desc"}]}
  ]
  guid = "ZuV6Byx_FJTtxRbw6j6SIzeALxo"
}
