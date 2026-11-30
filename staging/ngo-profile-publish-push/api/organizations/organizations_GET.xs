// CONVENTIONAL PUBLIC DIRECTORY. Profile source is ngo_public_profile; pets remain on pet_revision until the pet cutover.
query organizations verb=GET {
  api_group = "Organizations"
  auth = "user"
  input {
    int cursor?=0 filters=min:0
    bool available_only?=false
    text? name? filters=trim
    text? city? filters=trim
    text? uf? filters=trim|upper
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
    var $cursor { value = $input.cursor == 0 ? null : $input.cursor }
    db.query ngo_public_profile {
      where = $db.ngo_public_profile.published == true && $db.ngo_public_profile.owner_id <? $cursor && $db.ngo_public_profile.name includes? $input.name && $db.ngo_public_profile.city ==? $input.city && $db.ngo_public_profile.uf ==? $input.uf
      sort = {owner_id: "desc"}
      return = {type: "list", paging: {page: 1, per_page: 21, totals: false}}
      output = ["items.owner_id", "items.name", "items.description", "items.city", "items.uf", "items.public_phone", "items.public_email"]
    } as $result
    var $items { value = [] }
    var $processed { value = 0 }
    var $last_cursor { value = 0 }
    foreach ($result.items) {
      each as $row {
        conditional {
          if ($processed < 20) {
            db.query pet_revision {
              join = {
                newer: {
                  table: "pet_revision"
                  type: "left"
                  where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision
                }
              }
              where = $db.newer.id == null && $db.pet_revision.owner_id == $row.owner_id && $db.pet_revision.fields.status == "DISPONIVEL"
              return = {type: "count"}
            } as $available
            var.update $processed { value = $processed + 1 }
            var.update $last_cursor { value = $row.owner_id }
            conditional {
              if (!$input.available_only || $available > 0) {
                var.update $items { value = $items|push:{id: $row.owner_id, name: $row.name, description: $row.description, city: $row.city, uf: $row.uf, public_phone: $row.public_phone, public_email: $row.public_email, available_pets: $available} }
              }
            }
          }
        }
      }
    }
    var $has_more { value = ($result.items|count) > 20 }
    var $next_cursor { value = $has_more ? $last_cursor : null }
  }
  response = {data: {items: $items, has_more: $has_more, next_cursor: $next_cursor}}
  history = 0
  guid = "mqALsLso9ffwLZRq3aWSVVxFUL4"
}
