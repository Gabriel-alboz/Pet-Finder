// A completed adoption has one row per pet, enforced by unique pet_id.
table adoption_completed {
  auth = false
  schema {
    int id
    int pet_id { table = "pet" }
    int adopter_id { table = "user" }
    int ngo_id { table = "user" }
    uuid request_id
    timestamp completed_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "pet_id"}]}
    {type: "btree|unique", field: [{name: "request_id"}]}
  ]
  guid = "2iIuFY7YlhAKpQ-lsb-SAfeZDJM"
}
