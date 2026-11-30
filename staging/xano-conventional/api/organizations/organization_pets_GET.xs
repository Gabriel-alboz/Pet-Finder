// LOCAL CANDIDATE. Requires an explicitly published institution; only available pets are public.
query "organizations/{ngo_id}/pets" verb=GET {
  api_group = "Organizations"
  auth = "user"
  input {
    int ngo_id filters=min:1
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
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.query ngo_public_profile {
      where = $db.ngo_public_profile.owner_id == $input.ngo_id && $db.ngo_public_profile.published == true
      return = {type: "single"}
      output = ["owner_id"]
    } as $profile
    precondition ($profile != null) {
      error_type = "notfound"
      error = "Organizacao indisponivel."
    }
    db.query pet {
      where = $db.pet.owner_id == $input.ngo_id && $db.pet.status == "DISPONIVEL"
      sort = {created_at: "desc", id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.id", "items.owner_id", "items.created_at", "items.updated_at", "items.age_months", "items.age_range", "items.breed", "items.city", "items.color", "items.compatible_animals", "items.compatible_children", "items.description", "items.dewormed", "items.energy_level", "items.name", "items.neutered", "items.personality", "items.sex", "items.size", "items.special_needs", "items.special_needs_description", "items.species", "items.status", "items.suitable_home_types", "items.uf", "items.vaccinated", "items.weight_kg"]
    } as $pets
  }
  response = {data: $pets}
  history = 0
}
