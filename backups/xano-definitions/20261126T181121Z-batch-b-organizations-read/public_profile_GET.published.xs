// LOCAL B CANDIDATE. PUT withheld pending native uniqueness tests.
query "ngo/public-profile" verb=GET {
  api_group = "Organizations"
  auth = "user"

  input {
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
  
    precondition ($actor.account_type === "ONG") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
  
    db.query ngo_public_revision {
      where = $db.ngo_public_revision.owner_id == $auth.id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["revision", "published", "fields"]
    } as $current
  
    var $revision {
      value = $current == null ? -1 : $current.revision
    }
  
    var $data {
      value = {
        revision : -1
        published: false
        fields   : {name: "", description: "", city: "", uf: "", public_phone: "", public_email: ""}
      }
    }
  
    conditional {
      if ($current != null) {
        var.update $data {
          value = {
            revision : $current.revision
            published: $current.published
            fields   : {name: $current.fields.name, description: $current.fields.description, city: $current.fields.city, uf: $current.fields.uf, public_phone: $current.fields.public_phone, public_email: $current.fields.public_email}
          }
        }
      }
    }
  }

  response = {data: $data}
  history = 0
}