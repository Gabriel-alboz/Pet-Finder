// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
query "pets/{pet_id}" verb=GET {
  api_group = "Pets"
  auth = "user"

  input {
    int pet_id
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
      output = ["pet_id", "owner_id", "revision", "fields"]
    } as $current
  
    precondition ($current != null && $current.owner_id == $root.owner_id) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
  
    precondition ($current.fields.status == "DISPONIVEL" || ($actor.account_type === "ONG" && $root.owner_id == $auth.id)) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
  }

  response = {
    data: {id: $input.pet_id, owner_id: $root.owner_id, revision: $current.revision, age_months: $current.fields.age_months, age_range: $current.fields.age_range, breed: $current.fields.breed, city: $current.fields.city, color: $current.fields.color, compatible_animals: $current.fields.compatible_animals, compatible_children: $current.fields.compatible_children, description: $current.fields.description, dewormed: $current.fields.dewormed, energy_level: $current.fields.energy_level, name: $current.fields.name, neutered: $current.fields.neutered, personality: $current.fields.personality, sex: $current.fields.sex, size: $current.fields.size, special_needs: $current.fields.special_needs, special_needs_description: $current.fields.special_needs_description, species: $current.fields.species, status: $current.fields.status, suitable_home_types: $current.fields.suitable_home_types, uf: $current.fields.uf, vaccinated: $current.fields.vaccinated, weight_kg: $current.fields.weight_kg}
  }

  history = 0
}