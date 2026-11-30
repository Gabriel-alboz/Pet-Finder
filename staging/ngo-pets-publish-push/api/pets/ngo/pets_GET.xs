// LOCAL CANDIDATE. Not published; requires selective batch approval.
query "ngo/pets" verb=GET {
  api_group = "Pets"
  auth = "user"
  input {
    int page?=1 filters=min:1
    int per_page?=20 filters=min:1|max:20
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
    precondition ($actor.account_type === "ONG") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.query pet {
      where = $db.pet.owner_id == $auth.id
      sort = {created_at: "desc", id: "desc"}
      output = ["id", "owner_id", "created_at", "updated_at", "age_months", "age_range", "breed", "city", "color", "compatible_animals", "compatible_children", "description", "dewormed", "energy_level", "name", "neutered", "personality", "sex", "size", "special_needs", "special_needs_description", "species", "status", "suitable_home_types", "uf", "vaccinated", "weight_kg"]
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
    } as $pets
  }
  response = {data: $pets}
  history = 0
  guid = "nIkcBIjCN5sbrM9DRgmdbcUF2QQ"
}
