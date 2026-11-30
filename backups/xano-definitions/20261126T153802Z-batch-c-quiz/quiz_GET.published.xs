// LOCAL CANDIDATE. Publication requires batch approval.
query quiz verb=GET {
  api_group = "Quiz"
  auth = "user"

  input {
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
  
    precondition ($actor != null && $actor.account_type === "ADOTANTE") {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
  
    db.get quiz_response {
      field_name = "user_id"
      field_value = $auth.id
      output = ["answers", "version", "updated_at"]
    } as $record
  
    var $data {
      value = null
    }
  
    conditional {
      if ($record != null) {
        var.update $data {
          value = {
            version   : $record.version
            updated_at: $record.updated_at
            answers   : {accept_special_needs: $record.answers.accept_special_needs, activity_level: $record.answers.activity_level, age_range: $record.answers.age_range, city: $record.answers.city, daily_time: $record.answers.daily_time, experience: $record.answers.experience, has_children: $record.answers.has_children, has_other_animals: $record.answers.has_other_animals, home_type: $record.answers.home_type, outdoor_space: $record.answers.outdoor_space, personality: $record.answers.personality, size: $record.answers.size, species: $record.answers.species, uf: $record.answers.uf}
          }
        }
      }
    }
  }

  response = {data: $data}
  history = 0
}