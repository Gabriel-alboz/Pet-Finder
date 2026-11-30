// LOCAL B CANDIDATE. Explicit opt-in only. No data is copied from user.
table ngo_public_revision {
  auth = false
  schema {
    int id
    int owner_id { table = "user" }
    int revision filters=min:0
    // Writers must supply published explicitly; reads require published == true.
    bool published?
    timestamp created_at?=now
    json fields
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "owner_id"}, {name: "revision"}]}
  ]
}
