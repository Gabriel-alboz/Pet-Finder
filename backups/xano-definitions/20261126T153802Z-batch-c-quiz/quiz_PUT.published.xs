// LOCAL CANDIDATE. Publication requires batch approval.
query quiz verb=PUT {
  api_group = "Quiz"
  auth = "user"

  input {
    bool accept_special_needs
    text activity_level filters=trim
    text age_range filters=trim
    text city filters=trim
    text daily_time filters=trim
    text experience filters=trim
    bool has_children
    bool has_other_animals
    text home_type filters=trim
    bool outdoor_space
    text personality filters=trim
    text size filters=trim
    text species filters=trim
    text uf filters=trim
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
  
    var $allowed_species {
      value = ["CAO", "GATO", "OUTRO", "SEM_PREFERENCIA"]
    }
  
    precondition ($allowed_species|some:$$ === $input.species) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $allowed_size {
      value = ["GRANDE", "MEDIO", "PEQUENO", "SEM_PREFERENCIA"]
    }
  
    precondition ($allowed_size|some:$$ === $input.size) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $allowed_home_type {
      value = ["APARTAMENTO", "CASA", "SITIO"]
    }
  
    precondition ($allowed_home_type|some:$$ === $input.home_type) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $allowed_daily_time {
      value = ["1_A_3H", "ATE_1H", "MAIS_3H"]
    }
  
    precondition ($allowed_daily_time|some:$$ === $input.daily_time) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $allowed_activity_level {
      value = ["ALTO", "BAIXO", "MODERADO"]
    }
  
    precondition ($allowed_activity_level|some:$$ === $input.activity_level) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $allowed_age_range {
      value = ["ADULTO", "FILHOTE", "IDOSO", "SEM_PREFERENCIA"]
    }
  
    precondition ($allowed_age_range|some:$$ === $input.age_range) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $allowed_personality {
      value = ["BRINCALHAO", "INDEPENDENTE", "SEM_PREFERENCIA", "TRANQUILO"]
    }
  
    precondition ($allowed_personality|some:$$ === $input.personality) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $allowed_experience {
      value = ["ALGUMA", "EXPERIENTE", "PRIMEIRA_ADOCAO"]
    }
  
    precondition ($allowed_experience|some:$$ === $input.experience) {
      error_type = "inputerror"
      error = "Confira as respostas do quiz."
    }
  
    var $ufs {
      value = [
        "AC"
        "AL"
        "AP"
        "AM"
        "BA"
        "CE"
        "DF"
        "ES"
        "GO"
        "MA"
        "MT"
        "MS"
        "MG"
        "PA"
        "PB"
        "PR"
        "PE"
        "PI"
        "RJ"
        "RN"
        "RS"
        "RO"
        "RR"
        "SC"
        "SP"
        "SE"
        "TO"
      ]
    }
  
    precondition ($ufs|some:$$ === $input.uf && ($input.city|strlen) > 0 && ($input.city|strlen) <= 120) {
      error_type = "inputerror"
      error = "Confira sua localizacao."
    }
  
    db.add_or_edit quiz_response {
      field_name = "user_id"
      field_value = $auth.id
      data = {
        user_id   : $auth.id
        version   : 1
        updated_at: now
        answers   : {
        accept_special_needs: $input.accept_special_needs
        activity_level      : $input.activity_level
        age_range           : $input.age_range
        city                : $input.city
        daily_time          : $input.daily_time
        experience          : $input.experience
        has_children        : $input.has_children
        has_other_animals   : $input.has_other_animals
        home_type           : $input.home_type
        outdoor_space       : $input.outdoor_space
        personality         : $input.personality
        size                : $input.size
        species             : $input.species
        uf                  : $input.uf
      }
      }
    } as $saved
  }

  response = {data: {saved: true}}
  history = 0
}