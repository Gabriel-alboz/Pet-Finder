// Candidate only; return the stored path for a public or owned pet.
query "pets/{pet_id}/photo" verb=GET {
  api_group = "Pets"
  auth = "user"
  input {
    int pet_id filters=min:1
  }
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id", "status"]
    } as $pet
    precondition ($pet != null && ($pet.status === "DISPONIVEL" || $pet.owner_id == $auth.id)) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    db.get pet_photo {
      field_name = "pet_id"
      field_value = $input.pet_id
      output = ["photo"]
    } as $photo
    var $path {
      value = $photo == null ? null : $photo.photo.path
    }
  }
  response = {data: {pet_id: $input.pet_id, path: $path}}
  history = 0
}
