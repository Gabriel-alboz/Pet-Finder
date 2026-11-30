// LOCAL BATCH E ONLY. No remote migration.
table conversation {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    uuid? request_id?
    int? pet_id? { table = "pet" }
    int adopter_id { table = "user" }
    int ngo_id { table = "user" }
    text pet_name
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "request_id"}]}
    {type: "btree|unique", field: [{name: "adopter_id"}, {name: "pet_id"}, {name: "ngo_id"}]}
    {type: "btree", field: [{name: "adopter_id"}, {name: "id", op: "desc"}]}
    {type: "btree", field: [{name: "ngo_id"}, {name: "id", op: "desc"}]}
  ]
  guid = "5Tf9qfW8KgSLakNLKD_PCciYOpI"
}
