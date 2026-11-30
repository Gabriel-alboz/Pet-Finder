table adoption_request_history {
  auth = false
  schema {
    int id
    uuid request_id
    enum status {
      values = ["PENDENTE", "EM_ANALISE", "APROVADA", "RECUSADA", "CANCELADA", "CONCLUIDA"]
    }
    enum actor_type { values = ["ADOTANTE", "ONG"] }
    timestamp changed_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree", field: [{name: "request_id"}, {name: "changed_at", op: "desc"}]}
  ]
  guid = "elAxoMF7rdDvL364jyiEH_j43_M"
}
