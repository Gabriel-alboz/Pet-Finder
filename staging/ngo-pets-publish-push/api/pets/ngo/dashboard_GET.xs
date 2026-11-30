// LOCAL CANDIDATE. Dashboard counts from the conventional pet source.
query "ngo/dashboard" verb=GET {
  api_group = "Pets"
  auth = "user"
  input { }
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    util.set_header {
      value = "Vary: Authorization"
      duplicates = "append"
    }
    db.get user {
      field_name = "id"
      field_value = $auth.id
      output = ["id", "account_type"]
    } as $actor
    precondition ($actor != null && $actor.account_type === "ONG") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.query pet {
      where = $db.pet.owner_id == $auth.id
      return = {type: "count"}
    } as $total_pets
    db.query pet {
      where = $db.pet.owner_id == $auth.id && $db.pet.status == "DISPONIVEL"
      return = {type: "count"}
    } as $available_pets
    db.query pet {
      where = $db.pet.owner_id == $auth.id && $db.pet.status == "ADOTADO"
      return = {type: "count"}
    } as $adopted_pets
    db.query pet {
      where = $db.pet.owner_id == $auth.id && $db.pet.status == "ARQUIVADO"
      return = {type: "count"}
    } as $archived_pets
    db.query pet {
      where = $db.pet.owner_id == $auth.id && $db.pet.status == "PAUSADO"
      return = {type: "count"}
    } as $paused_pets
  }
  response = {data: {total_pets: $total_pets, available_pets: $available_pets, adopted_pets: $adopted_pets, archived_pets: $archived_pets, paused_pets: $paused_pets}}
  history = 0
  guid = "4ADiwoEsTMZgFY1mUNMwl2QyKBY"
}
