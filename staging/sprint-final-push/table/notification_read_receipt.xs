// LOCAL BATCH E ONLY. No remote migration.
table notification_read_receipt {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    int notification_id { table = "notification" }
    int user_id { table = "user" }
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "notification_id"}, {name: "user_id"}]}
  ]
  guid = "Oz23asW_U0cObbelD4JGAiAq_YA"
}
