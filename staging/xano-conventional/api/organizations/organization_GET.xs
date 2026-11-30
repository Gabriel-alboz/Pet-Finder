// LOCAL CANDIDATE. Published profile only; no account/private columns.
query "organizations/{ngo_id}" verb=GET {
  api_group = "Organizations"
  auth = "user"
  input {
    int ngo_id filters=min:1
  }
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
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.query ngo_public_profile {
      where = $db.ngo_public_profile.owner_id == $input.ngo_id && $db.ngo_public_profile.published == true
      return = {type: "single"}
      output = ["owner_id", "name", "description", "city", "uf", "public_phone", "public_email"]
    } as $profile
    precondition ($profile != null) {
      error_type = "notfound"
      error = "Organizacao indisponivel."
    }
    db.query pet {
      where = $db.pet.owner_id == $profile.owner_id && $db.pet.status == "DISPONIVEL"
      return = {type: "count"}
    } as $available
  }
  response = {data: {id: $profile.owner_id, name: $profile.name, description: $profile.description, city: $profile.city, uf: $profile.uf, public_phone: $profile.public_phone, public_email: $profile.public_email, available_pets: $available}}
  history = 0
}
