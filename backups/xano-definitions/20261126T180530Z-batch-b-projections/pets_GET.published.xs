// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
query pets verb=GET {
  api_group = "Pets"
  auth = "user"

  input {
    int page?=1 filters=min:1
    int per_page?=20 filters=min:1|max:20
    text? name? filters=trim
    text? species? filters=trim
    text? breed? filters=trim
    text? sex? filters=trim
    text? size? filters=trim
    text? age_range? filters=trim
    text? city? filters=trim
    text? uf? filters=trim
    text? energy_level? filters=trim
    bool? compatible_children?
    bool? compatible_animals?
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
  
    db.query pet_revision {
      join = {
        newer: {
          table: "pet_revision"
          type : "left"
          where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision
        }
      }
    
      where = $db.newer.id == null && $db.pet_revision.fields.status == "DISPONIVEL" && $db.pet_revision.fields.name includes? $input.name && $db.pet_revision.fields.species ==? $input.species && $db.pet_revision.fields.breed includes? $input.breed && $db.pet_revision.fields.sex ==? $input.sex && $db.pet_revision.fields.size ==? $input.size && $db.pet_revision.fields.age_range ==? $input.age_range && $db.pet_revision.fields.city ==? $input.city && $db.pet_revision.fields.uf ==? $input.uf && $db.pet_revision.fields.energy_level ==? $input.energy_level && $db.pet_revision.fields.compatible_children ==? $input.compatible_children && $db.pet_revision.fields.compatible_animals ==? $input.compatible_animals
      sort = {created_at: "desc", pet_id: "desc"}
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
        "pageTotal"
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