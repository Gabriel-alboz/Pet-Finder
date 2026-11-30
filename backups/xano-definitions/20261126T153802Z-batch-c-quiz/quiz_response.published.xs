// LOCAL CANDIDATE; unique owner supports one current quiz per adopter.
table quiz_response {
  auth = false

  schema {
    int id
    timestamp created_at?=now
    timestamp updated_at?=now
    int user_id {
      table = "user"
    }
  
    int version?=1
    json answers
  }

  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "user_id"}]}
  ]
}