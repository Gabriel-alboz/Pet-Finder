// CONVENTIONAL INSTITUTIONAL PROFILE. owner_id is derived from auth.
query "ngo/public-profile" verb=GET {
  api_group = "Organizations"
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
    db.query ngo_public_profile {
      where = $db.ngo_public_profile.owner_id == $auth.id
      return = {type: "single"}
      output = ["id", "published", "name", "description", "city", "uf", "public_phone", "public_email", "updated_at"]
    } as $profile
    var $data { value = {published: false, fields: {name: "", description: "", city: "", uf: "", public_phone: "", public_email: ""}, updated_at: null} }
    conditional {
      if ($profile != null) {
        var.update $data { value = {published: $profile.published, fields: {name: $profile.name, description: $profile.description, city: $profile.city, uf: $profile.uf, public_phone: $profile.public_phone, public_email: $profile.public_email}, updated_at: $profile.updated_at} }
      }
    }
  }
  response = {data: $data}
  history = 0
  guid = "f-5_BFI-yzn5N0CNLp_n3L3ft-M"
}
