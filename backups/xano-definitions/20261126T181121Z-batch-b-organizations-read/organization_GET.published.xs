// LOCAL B CANDIDATE ONLY; no private profile projection.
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
  
    db.query ngo_public_revision {
      where = $db.ngo_public_revision.owner_id == $input.ngo_id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["owner_id", "published", "fields"]
    } as $row
  
    precondition ($row != null && $row.published) {
      error_type = "notfound"
      error = "Organizacao indisponivel."
    }
  
    db.query pet_revision {
      join = {
        newer: {
          table: "pet_revision"
          type : "left"
          where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision
        }
      }
    
      where = $db.newer.id == null && $db.pet_revision.owner_id == $row.owner_id && $db.pet_revision.fields.status == "DISPONIVEL"
      return = {type: "count"}
    } as $available
  }

  response = {
    data: {id: $row.owner_id, name: $row.fields.name, description: $row.fields.description, city: $row.fields.city, uf: $row.fields.uf, public_phone: $row.fields.public_phone, public_email: $row.fields.public_email, available_pets: $available}
  }

  history = 0
}