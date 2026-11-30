// Candidate only; no remote publication.
table pet_photo {
  auth = false
  schema {
    int id
    int pet_id { table = "pet" }
    int owner_id { table = "user" }
    image? photo?
    timestamp updated_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "pet_id"}]}
  ]
}
