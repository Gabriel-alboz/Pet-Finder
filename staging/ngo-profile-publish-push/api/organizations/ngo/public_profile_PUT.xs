// CONVENTIONAL INSTITUTIONAL PROFILE. owner_id is derived from auth; public fields only.
query "ngo/public-profile" verb=PUT {
  api_group = "Organizations"
  auth = "user"
  input {
    bool published
    text name filters=trim
    text description filters=trim
    text city filters=trim
    text uf filters=trim|upper
    text public_phone?=null filters=trim
    text public_email?=null filters=trim|lower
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
    precondition ($actor != null && $actor.account_type === "ONG") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    precondition (($input.name|strlen) <= 200 && ($input.description|strlen) <= 2000 && ($input.city|strlen) <= 120) {
      error_type = "inputerror"
      error = "Confira os campos publicos."
    }
    precondition ("/^(?:[0-9]{10,11})?$/"|regex_matches:($input.public_phone ?? "")) {
      error_type = "inputerror"
      error = "Confira o telefone publico."
    }
    precondition ("/^$|^[^[:space:]@]+@[^[:space:]@]+[.][^[:space:]@]+$/"|regex_matches:($input.public_email ?? "")) {
      error_type = "inputerror"
      error = "Confira o email publico."
    }
    var $ufs { value = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"] }
    precondition ($ufs|some:$$ === $input.uf) {
      error_type = "inputerror"
      error = "Confira a UF."
    }
    precondition (!$input.published || (($input.name|strlen) > 0 && ($input.description|strlen) > 0 && ($input.city|strlen) > 0)) {
      error_type = "inputerror"
      error = "Preencha a apresentacao antes de publicar."
    }
    db.query ngo_public_profile {
      where = $db.ngo_public_profile.owner_id == $auth.id
      return = {type: "single"}
      output = ["id"]
    } as $existing
    conditional {
      if ($existing == null) {
        db.add ngo_public_profile {
          data = {owner_id: $auth.id, name: $input.name, description: $input.description, city: $input.city, uf: $input.uf, public_phone: ($input.public_phone ?? ""), public_email: ($input.public_email ?? ""), published: $input.published, created_at: now, updated_at: now}
        } as $saved
      }
      else {
        db.edit ngo_public_profile {
          field_name = "id"
          field_value = $existing.id
          data = {name: $input.name, description: $input.description, city: $input.city, uf: $input.uf, public_phone: ($input.public_phone ?? ""), public_email: ($input.public_email ?? ""), published: $input.published, updated_at: now}
        } as $saved
      }
    }
  }
  response = {data: {saved: true, id: $saved.id}}
  history = 0
  guid = "jTRkD7dJrOysCv5Zqi7fUgSey9Q"
}
