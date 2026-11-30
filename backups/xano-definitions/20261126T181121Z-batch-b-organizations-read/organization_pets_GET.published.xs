// LOCAL B CANDIDATE. Only available pets of an explicitly published organization.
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
    
      where = $db.newer.id == null && $db.pet_revision.owner_id == $input.ngo_id && $db.pet_revision.fields.status == "DISPONIVEL"
      sort = {pet_id: "desc"}
      return = {
        type  : "list"
        paging: {
          page    : $input.page
          per_page: $input.per_page
          totals  : true
        }
      }
    
      output = [
        "curPage"
        "nextPage"
        "itemsTotal"
        "items.pet_id"
        "items.owner_id"
        "items.revision"
        "items.fields"
      ]
    } as $result
  
    var $items {
      value = $result.items|map:{id: $$.pet_id, owner_id: $$.owner_id, revision: $$.revision, age_months: $$.fields.age_months, age_range: $$.fields.age_range, breed: $$.fields.breed, city: $$.fields.city, color: $$.fields.color, compatible_animals: $$.fields.compatible_animals, compatible_children: $$.fields.compatible_children, description: $$.fields.description, dewormed: $$.fields.dewormed, energy_level: $$.fields.energy_level, name: $$.fields.name, neutered: $$.fields.neutered, personality: $$.fields.personality, sex: $$.fields.sex, size: $$.fields.size, special_needs: $$.fields.special_needs, special_needs_description: $$.fields.special_needs_description, species: $$.fields.species, status: $$.fields.status, suitable_home_types: $$.fields.suitable_home_types, uf: $$.fields.uf, vaccinated: $$.fields.vaccinated, weight_kg: $$.fields.weight_kg}
    }
  }

  response = {
    data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}
  }

  history = 0
}