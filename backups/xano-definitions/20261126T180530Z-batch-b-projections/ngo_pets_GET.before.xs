// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.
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
  
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
  
    precondition ($actor.account_type === "ONG") {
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
    
      where = $db.newer.id == null && $db.pet_revision.owner_id == $auth.id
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
      value = $result.items|map:($$.fields|set:"id":$$.pet_id|set:"owner_id":$$.owner_id|set:"revision":$$.revision)
    }
  }

  response = {
    data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}
  }

  history = 0
}