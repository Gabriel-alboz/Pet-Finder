// LOCAL ADDITIVE MODEL. Not published. One mutable public projection per NGO.
table ngo_public_profile {
  auth = false
  schema {
    int id
    int owner_id { table = "user" }
    text name filters=trim
    text description filters=trim
    text city filters=trim
    text uf filters=trim|upper
    text public_phone? filters=trim
    text public_email? filters=trim|lower
    bool published?=false
    timestamp created_at?=now
    timestamp updated_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "owner_id"}]}
    {type: "btree", field: [{name: "published"}, {name: "uf"}, {name: "city"}]}
  ]
  guid = "E0-jBbcfc7fY18uUJsnQYD6DgsU"
}
