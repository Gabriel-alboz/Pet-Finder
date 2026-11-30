// LOCAL BATCH E ONLY. No remote migration.
table conversation_participant {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    int conversation_id { table = "conversation" }
    int user_id { table = "user" }
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "conversation_id"}, {name: "user_id"}]}
  ]
  guid = "6a-dgNZVTkE1vW8pCXiixqWhwLo"
}
