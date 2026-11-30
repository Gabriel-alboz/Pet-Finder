// Immutable routing index. Current status lives in the accepted pet revision.
// LOCAL CANDIDATE ONLY; not authorized for publication.
table adoption_request_index {
  auth = false
  schema {
    int id
    uuid request_id
    int pet_id { table = "pet" }
    int adopter_id { table = "user" }
    int ngo_id { table = "user" }
    timestamp created_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "request_id"}]}
    {type: "btree", field: [{name: "adopter_id"}, {name: "created_at", op: "desc"}]}
    {type: "btree", field: [{name: "ngo_id"}, {name: "created_at", op: "desc"}]}
  ]
}
