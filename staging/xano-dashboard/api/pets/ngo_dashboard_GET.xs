// LOCAL B READ CANDIDATE. Counts can span concurrent statements; client rejects inconsistent partitions.
query "ngo/dashboard" verb=GET {
  api_group = "Pets"
  auth = "user"
  input {}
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
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = $db.newer.id == null && $db.pet_revision.owner_id == $auth.id
      return = {type: "count"}
    } as $total_pets
    db.query pet_revision {
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = $db.newer.id == null && $db.pet_revision.owner_id == $auth.id && $db.pet_revision.fields.status == "DISPONIVEL"
      return = {type: "count"}
    } as $available_pets
    db.query pet_revision {
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = $db.newer.id == null && $db.pet_revision.owner_id == $auth.id && $db.pet_revision.fields.status == "ADOTADO"
      return = {type: "count"}
    } as $adopted_pets
    db.query pet_revision {
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = $db.newer.id == null && $db.pet_revision.owner_id == $auth.id && $db.pet_revision.fields.status == "ARQUIVADO"
      return = {type: "count"}
    } as $archived_pets
    db.query pet_revision {
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = $db.newer.id == null && $db.pet_revision.owner_id == $auth.id && $db.pet_revision.fields.status == "PAUSADO"
      return = {type: "count"}
    } as $paused_pets

  }
  response = {data: {total_pets: $total_pets, available_pets: $available_pets, adopted_pets: $adopted_pets, archived_pets: $archived_pets, paused_pets: $paused_pets}}
  history = 0
}
