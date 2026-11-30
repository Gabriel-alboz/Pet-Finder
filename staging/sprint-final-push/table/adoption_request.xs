// Conventional adoption request source. One active request per adopter/pet.
table adoption_request {
  auth = false
  schema {
    int id
    uuid request_id
    int adopter_id { table = "user" }
    int ngo_id { table = "user" }
    int pet_id { table = "pet" }
    text message filters=trim
    enum status {
      values = ["PENDENTE", "EM_ANALISE", "APROVADA", "RECUSADA", "CANCELADA", "CONCLUIDA"]
    }
    timestamp created_at?=now
    timestamp updated_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "request_id"}]}
    {type: "btree|unique", field: [{name: "adopter_id"}, {name: "pet_id"}]}
    {type: "btree", field: [{name: "ngo_id"}, {name: "created_at", op: "desc"}]}
    {type: "btree", field: [{name: "pet_id"}, {name: "status"}]}
  ]
  guid = "T0CufDt45Hl2c4I_dCgK7OlusXA"
}
