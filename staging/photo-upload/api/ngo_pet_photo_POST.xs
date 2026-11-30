// Candidate only. Binary decoding, token validation and persistence require runtime verification.
query "ngo/pets/{pet_id}/photo" verb=POST {
  api_group = "Pets"
  auth = "user"
  input {
    int pet_id filters=min:1
    text image_base64 filters=max:6990508
    text attestation { sensitive = true }
  }
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    db.get user {
      field_name = "id"
      field_value = $auth.id
      output = ["id", "account_type"]
    } as $actor
    precondition ($actor != null && $actor.account_type === "ONG") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id"]
    } as $pet
    precondition ($pet != null && $pet.owner_id == $auth.id) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    security.jws_decode {
      token = $input.attestation
      key = $env.PETFINDER_PHOTO_ATTESTATION_KEY
      signature_algorithm = "HS256"
    } as $claim
    precondition ($claim.purpose === "pet-photo-v1" && $claim.owner_id == $auth.id && $claim.pet_id == $input.pet_id && $claim.iat <= (now / 1000) && $claim.exp >= (now / 1000) && ($claim.exp - $claim.iat) <= 120 && $claim.image_sha256 === ($input.image_base64|sha256) && ($claim.jti|strlen) === 32) {
      error_type = "accessdenied"
      error = "Foto nao autorizada."
    }
    db.add pet_photo_nonce {
      data = {nonce: $claim.jti, created_at: now}
    } as $nonce
    storage.create_file_resource {
      filename = "pet-photo.jpg"
      filedata = ($input.image_base64|base64_decode)
    } as $resource
    storage.create_image {
      value = $resource
      access = "public"
      filename = "pet-photo.jpg"
    } as $stored
    db.add_or_edit pet_photo {
      field_name = "pet_id"
      field_value = $input.pet_id
      data = {pet_id: $input.pet_id, owner_id: $auth.id, photo: $stored, updated_at: now}
    } as $saved
  }
  response = {data: {saved: true, pet_id: $input.pet_id}}
  history = 0
}
