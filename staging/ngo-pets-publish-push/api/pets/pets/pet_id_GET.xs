// LOCAL CANDIDATE. Not published; requires selective batch approval.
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
    precondition ($actor != null) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    precondition ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id", "created_at", "updated_at", "age_months", "age_range", "breed", "city", "color", "compatible_animals", "compatible_children", "description", "dewormed", "energy_level", "name", "neutered", "personality", "sex", "size", "special_needs", "special_needs_description", "species", "status", "suitable_home_types", "uf", "vaccinated", "weight_kg"]
    } as $pet
    precondition ($pet != null && ($pet.status == "DISPONIVEL" || ($actor.account_type == "ONG" && $pet.owner_id == $auth.id))) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
  }
  response = {data: $pet}
  history = 0
  guid = "EkFlCOJqL8HukTLs2jz0WiZ87Tc"
}
