// Candidate only. One bounded lookup for photos visible to the current user.
query "photos/lookup" verb=POST {
  api_group = "Pets"
  auth = "user"
  input {
    int[] pet_ids
  }
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    precondition (($input.pet_ids|count) > 0 && ($input.pet_ids|count) <= 20) {
      error_type = "inputerror"
      error = "Confira os animais."
    }
    db.query pet_photo {
      join = {pet: {table: "pet", type: "inner", where: $db.pet.id == $db.pet_photo.pet_id}}
      where = $db.pet_photo.pet_id in $input.pet_ids && $db.pet_photo.owner_id == $db.pet.owner_id && ($db.pet.status === "DISPONIVEL" || $db.pet.owner_id == $auth.id)
      return = {type: "list"}
      output = ["pet_id", "photo"]
    } as $rows
    var $items {
      value = $rows|map:{pet_id: $$.pet_id, path: $$.photo.path}
    }
  }
  response = {data: {items: $items}}
  history = 0
}
