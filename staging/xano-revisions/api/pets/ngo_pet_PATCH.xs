// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
query "ngo/pets/{pet_id}" verb=PATCH {
  api_group = "Pets"
  auth = "user"
  input {
    int pet_id
    int expected_revision filters=min:0
    int? age_months?
    text age_range filters=trim
    text breed filters=trim
    text city filters=trim
    text color filters=trim
    bool? compatible_animals?
    bool? compatible_children?
    text description filters=trim
    bool? dewormed?
    text energy_level filters=trim
    text name filters=trim
    bool? neutered?
    text personality filters=trim
    text sex filters=trim
    text size filters=trim
    bool? special_needs?
    text special_needs_description filters=trim
    text species filters=trim
    text status filters=trim
    json suitable_home_types
    text uf filters=trim
    bool? vaccinated?
    decimal? weight_kg?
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
    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id"]
    } as $root
    precondition ($root != null) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    db.query pet_revision {
      where = $db.pet_revision.pet_id == $input.pet_id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["pet_id", "owner_id", "revision", "fields", "requests"]
    } as $current
    precondition ($current != null && $current.owner_id == $root.owner_id) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    precondition ($root.owner_id == $auth.id) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    precondition ($current.revision == $input.expected_revision) {
      error_type = "inputerror"
      error = "Animal alterado; consulte novamente."
    }
    precondition ($current.fields.status != "ADOTADO") {
      error_type = "accessdenied"
      error = "Adocao concluida; registro protegido."
    }
    precondition ($current.revision < 200 || ($input.status === "ARQUIVADO" && $current.fields.status != "ARQUIVADO")) {
      error_type = "inputerror"
      error = "Limite de novas alteracoes atingido; solicitacoes existentes continuam disponiveis."
    }
    precondition (($input.name|strlen) <= 120) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.breed|strlen) <= 120) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.color|strlen) <= 80) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.description|strlen) <= 3000) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.personality|strlen) <= 1000) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.special_needs_description|strlen) <= 1000) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.city|strlen) <= 120) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.name|strlen) > 0) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.city|strlen) > 0) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.description|strlen) > 0) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $allowed_species { value = ["CAO", "GATO", "OUTRO"] }
    precondition ($allowed_species|some:$$ === $input.species) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $allowed_sex { value = ["DESCONHECIDO", "FEMEA", "MACHO"] }
    precondition ($allowed_sex|some:$$ === $input.sex) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $allowed_age_range { value = ["ADULTO", "DESCONHECIDO", "FILHOTE", "IDOSO"] }
    precondition ($allowed_age_range|some:$$ === $input.age_range) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $allowed_size { value = ["DESCONHECIDO", "GRANDE", "MEDIO", "PEQUENO"] }
    precondition ($allowed_size|some:$$ === $input.size) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $allowed_energy_level { value = ["ALTO", "BAIXO", "DESCONHECIDO", "MODERADO"] }
    precondition ($allowed_energy_level|some:$$ === $input.energy_level) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $allowed_status { value = ["ARQUIVADO", "DISPONIVEL", "PAUSADO"] }
    precondition ($allowed_status|some:$$ === $input.status) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $ufs { value = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"] }
    precondition ($ufs|some:$$ === $input.uf) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition ($input.age_months == null || ($input.age_months >= 0 && $input.age_months <= 1200)) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition ($input.weight_kg == null || ($input.weight_kg > 0 && $input.weight_kg <= 1000)) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    precondition (($input.suitable_home_types|is_array) && ($input.suitable_home_types|count) <= 3) {
      error_type = "inputerror"
      error = "Confira os dados do animal."
    }
    var $homes { value = ["APARTAMENTO", "CASA", "SITIO"] }
    foreach ($input.suitable_home_types) {
      each as $home {
        precondition (($home|is_text) && ($homes|some:$$ === $home)) {
          error_type = "inputerror"
          error = "Confira a residencia compativel."
        }
      }
    }
    var $fields { value = {age_months: $input.age_months, age_range: $input.age_range, breed: $input.breed, city: $input.city, color: $input.color, compatible_animals: $input.compatible_animals, compatible_children: $input.compatible_children, description: $input.description, dewormed: $input.dewormed, energy_level: $input.energy_level, name: $input.name, neutered: $input.neutered, personality: $input.personality, sex: $input.sex, size: $input.size, special_needs: $input.special_needs, special_needs_description: $input.special_needs_description, species: $input.species, status: $input.status, suitable_home_types: $input.suitable_home_types, uf: $input.uf, vaccinated: $input.vaccinated, weight_kg: $input.weight_kg} }
    var $requests { value = $current.requests }
    try_catch {
      try {
        db.transaction {
          stack {
        db.add pet_revision {
          data = {pet_id: $input.pet_id, owner_id: $root.owner_id, actor_id: $auth.id,
            revision: ($input.expected_revision + 1), created_at: now,
            fields: $fields, requests: $requests}
        } as $accepted
          }
        }
      }
      catch {
        throw {
          name = "inputerror"
          value = "Nao foi possivel aceitar a alteracao. Consulte novamente."
        }
      }
    }

  }
  response = {data: {id: $input.pet_id, revision: ($input.expected_revision + 1)}}
  history = 0
}
