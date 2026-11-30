// LOCAL CANDIDATE ONLY. Publication and write tests require explicit approval.
query "account/profile" verb=PATCH {
  api_group = "Authentication"
  auth = "user"
  input {
    text name filters=trim
    text phone filters=trim
    text address filters=trim
    text city filters=trim
    text uf filters=trim|upper
    text? about_me?=null filters=trim
    text? description?=null filters=trim
    json? adoption_preferences?=null
  }
  stack {
    util.set_header { value = "Cache-Control: private, no-store"
      duplicates = "replace" }
    util.set_header { value = "Vary: Authorization"
      duplicates = "append" }
    // Raw request body; never use the filtered $input for key inspection.
    util.get_raw_input {
      encoding = "none"
      exclude_middleware = false
    } as $raw_input
    var $raw_body { value = $raw_input }
    conditional {
      if ($raw_input|is_text) {
        try_catch {
          try {
            var.update $raw_body { value = $raw_input|json_decode }
          }
          catch {
            precondition (false) {
              error_type = "inputerror"
              error = "Corpo JSON invalido."
            }
          }
        }
      }
    }
    precondition (($raw_body|is_object) && !($raw_body|is_array)) {
      error_type = "inputerror"
      error = "Corpo JSON deve ser um objeto."
    }
    var $allowed_input_keys {
      value = ["name", "phone", "address", "city", "uf", "about_me", "description", "adoption_preferences"]
    }
    foreach ($raw_body|keys) {
      each as $input_key {
        precondition ($allowed_input_keys|some:$$ === $input_key) {
          error_type = "inputerror"
          error = "Parametros nao permitidos."
        }
      }
    }
    db.get user {
      field_name = "id"
      field_value = $auth.id
      output = ["id", "account_type", "adopter_profile", "ngo_profile"]
    } as $owner
    precondition ($owner != null) { error_type = "notfound"
      error = "Conta indisponivel." }
    precondition ($owner.account_type === "ADOTANTE" || $owner.account_type === "ONG") {
      error_type = "accessdenied"
     
      error = "Operacao nao autorizada."
    }
    precondition (($input.name|strlen) > 0 && ($input.name|strlen) <= 200 && ($input.address|strlen) > 0 && ($input.address|strlen) <= 300 && ($input.city|strlen) > 0 && ($input.city|strlen) <= 120) {
      error_type = "inputerror"
     
      error = "Confira os campos informados."
    }
    precondition ("/^[0-9]{10,11}$/"|regex_matches:$input.phone) {
      error_type = "inputerror"
     
      error = "Informe um telefone com DDD."
    }
    var $ufs { value = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"] }
    precondition ($ufs|some:$$ === $input.uf) {
      error_type = "inputerror"
     
      error = "Informe uma UF valida."
    }
    var $updates {
      value = {name: $input.name, phone: $input.phone, address: $input.address, city: $input.city, uf: $input.uf}
    }
    conditional {
      if ($owner.account_type === "ONG") {
        precondition ($input.about_me == null && $input.adoption_preferences == null) {
          error_type = "inputerror"
         
      error = "Campos incompatíveis com a conta."
        }
        precondition (($input.description|is_text) && ($input.description|strlen) > 0 && ($input.description|strlen) <= 2000) {
          error_type = "inputerror"
         
      error = "Confira a descricao institucional."
        }
        // Fail closed for malformed legacy JSON; never lose a stored identity document.
        precondition (($owner.ngo_profile|is_object) && !($owner.ngo_profile|is_array)) {
          error_type = "inputerror"
         
      error = "Perfil requer revisao administrativa."
        }
        var.update $updates {
          value = $updates|set:"ngo_profile":($owner.ngo_profile|set:"description":$input.description)
        }
      }
      else {
        precondition ($input.description == null && ($input.about_me|is_text) && ($input.about_me|strlen) <= 1000) {
          error_type = "inputerror"
         
      error = "Confira a apresentacao pessoal."
        }
        precondition (($owner.adopter_profile|is_object) && !($owner.adopter_profile|is_array)) {
          error_type = "inputerror"
         
      error = "Perfil requer revisao administrativa."
        }
        precondition (($input.adoption_preferences|is_object) && !($input.adoption_preferences|is_array)) {
          error_type = "inputerror"
         
      error = "Confira as preferencias."
        }
        var $p { value = $input.adoption_preferences }
        var $safe {
          value = {species: [], sizes: [], age_ranges: [], preferred_sex: null, preferred_city: "", preferred_uf: "", description: ""}
        }
        foreach (["species", "sizes", "age_ranges"]) {
          each as $key {
            var $items { value = $p|get:$key:null }
            precondition (($items|is_array) && ($items|count) <= 20) {
              error_type = "inputerror"
             
      error = "Confira as listas de preferencias."
            }
            foreach ($items) {
              each as $item {
                precondition (($item|is_text) && ($item|trim|strlen) > 0 && ($item|strlen) <= 50) {
                  error_type = "inputerror"
                 
      error = "Confira os itens de preferencias."
                }
              }
            }
            var.update $safe { value = $safe|set:$key:($items|map:($$|trim)|unique) }
          }
        }
        var $sex { value = $p|get:"preferred_sex":null }
        var $pcity { value = $p|get:"preferred_city":null }
        var $puf { value = $p|get:"preferred_uf":null }
        var $pdescription { value = $p|get:"description":null }
        precondition ($sex == null || (($sex|is_text) && ($sex|strlen) <= 50)) {
          error_type = "inputerror"
         
      error = "Confira a preferencia de sexo."
        }
        precondition (($pcity|is_text) && ($pcity|strlen) <= 120 && ($pdescription|is_text) && ($pdescription|strlen) <= 1000 && ($puf|is_text)) {
          error_type = "inputerror"
         
      error = "Confira os textos de preferencias."
        }
        var $normalized_uf { value = $puf|trim|to_upper }
        precondition ($normalized_uf === "" || ($ufs|some:$$ === $normalized_uf)) {
          error_type = "inputerror"
         
      error = "Confira a UF de interesse."
        }
        var.update $safe {
          value = $safe|set:"preferred_sex":$sex|set:"preferred_city":($pcity|trim)|set:"preferred_uf":$normalized_uf|set:"description":($pdescription|trim)
        }
        var.update $updates {
          value = $updates|set:"adopter_profile":($owner.adopter_profile|set:"about_me":$input.about_me|set:"adoption_preferences":$safe)
        }
      }
    }
    db.patch user {
      field_name = "id"
      field_value = $auth.id
      data = $updates
    } as $saved
  }
  response = {data: {updated: true}}
  history = 0
}
