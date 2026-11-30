// CONVENTIONAL PUBLIC NGO DETAIL. Profile source is ngo_public_profile; pets remain on pet_revision.
query "organizations/{ngo_id}" verb=GET {
  api_group = "Organizations"
  auth = "user"
  input { int ngo_id filters=min:1 }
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
    db.query pet_revision {
      join = {
        newer: {
          table: "pet_revision"
          type: "left"
          where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision
        }
      }
      where = $db.newer.id == null && $db.pet_revision.owner_id == $profile.owner_id && $db.pet_revision.fields.status == "DISPONIVEL"
      return = {type: "count"}
    } as $available
  }
  response = {data: {id: $profile.owner_id, name: $profile.name, description: $profile.description, city: $profile.city, uf: $profile.uf, public_phone: $profile.public_phone, public_email: $profile.public_email, available_pets: $available}}
  history = 0
  guid = "vuPH-oH00mDhCkbJjYGnTDH52EY"
}
