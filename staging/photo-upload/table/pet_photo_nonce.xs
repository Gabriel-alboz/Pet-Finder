// Candidate only; prevent replay of server attestations.
table pet_photo_nonce {
  auth = false
  schema {
    int id
    text nonce
    timestamp created_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "nonce"}]}
  ]
}
