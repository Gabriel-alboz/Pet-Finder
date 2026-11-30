// CANDIDATE ONLY. Requires batch B/D review and runtime proof before activation.
table pet_revision {
  auth = false

  schema {
    int id
    int pet_id {
      table = "pet"
    }
  
    int owner_id {
      table = "user"
    }
  
    int actor_id {
      table = "user"
    }
  
    int revision filters=min:0
    timestamp created_at?=now
    json fields
    json requests {
      sensitive = true
    }
  }

  index = [
    {type: "primary", field: [{name: "id"}]}
    {
      type : "btree|unique"
      field: [{name: "pet_id"}, {name: "revision"}]
    }
    {
      type : "btree"
      field: [
        {name: "owner_id"}
        {name: "pet_id"}
        {name: "revision", op: "desc"}
      ]
    }
  ]
}