// LOCAL B CANDIDATE. PUT withheld pending native uniqueness tests.
query "ngo/public-profile" verb=PUT {
  api_group = "Organizations"
  auth = "user"
  input {
    int expected_revision filters=min:-1
    bool published
    text name filters=trim
    text description filters=trim
    text city filters=trim
    text uf filters=trim|upper
    text public_phone filters=trim
    text public_email filters=trim|lower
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
    precondition ($actor.account_type === "ONG") { error_type = "accessdenied"
      error = "Operacao nao autorizada." }
    db.query ngo_public_revision {
      where = $db.ngo_public_revision.owner_id == $auth.id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["revision", "published", "fields"]
    } as $current
    var $revision { value = $current == null ? -1 : $current.revision }
    precondition ($input.expected_revision == $revision) { error_type = "inputerror"
      error = "Perfil alterado; consulte novamente." }
    precondition ($revision < 200 || ($current != null && $current.published == true && $input.published == false)) { error_type = "inputerror"
      error = "Limite de alteracoes atingido; ainda e possivel retirar a publicacao." }
    precondition (($input.name|strlen) <= 200 && ($input.description|strlen) <= 2000 && ($input.city|strlen) <= 120 && ($input.public_email|strlen) <= 254) { error_type = "inputerror"
      error = "Confira os campos publicos." }
    precondition ("/^(?:[0-9]{10,11})?$/"|regex_matches:$input.public_phone) { error_type = "inputerror"
      error = "Confira o telefone publico." }
    precondition ("/^$|^[^[:space:]@]+@[^[:space:]@]+[.][^[:space:]@]+$/"|regex_matches:$input.public_email) { error_type = "inputerror"
      error = "Confira o email publico." }
    var $ufs { value = ["", "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"] }
    precondition ($ufs|some:$$ === $input.uf) { error_type = "inputerror"
      error = "Confira a UF." }
    precondition (!$input.published || (($input.name|strlen) > 0 && ($input.city|strlen) > 0 && ($input.description|strlen) > 0 && $input.uf != "")) { error_type = "inputerror"
      error = "Preencha a apresentacao antes de publicar." }
    foreach ([$input.name, $input.description, $input.city]) {
      each as $text {
        precondition (!("/(?<![0-9])(?:[0-9]{14}|[0-9]{11}|[0-9]{3}[.][0-9]{3}[.][0-9]{3}-[0-9]{2}|[0-9]{2}[.][0-9]{3}[.][0-9]{3}.[0-9]{4}-[0-9]{2})(?![0-9])/"|regex_matches:$text)) { error_type = "inputerror"
          error = "Nao inclua documentos em textos publicos." }
      }
    }
    try_catch {
      try {
        db.add ngo_public_revision {
          data = {owner_id: $auth.id, revision: ($revision + 1), published: $input.published, created_at: now, fields: {name: $input.name, description: $input.description, city: $input.city, uf: $input.uf, public_phone: $input.public_phone, public_email: $input.public_email}}
        } as $accepted
      }
      catch {
        throw { name = "inputerror"
          value = "Nao foi possivel aceitar; consulte antes de repetir." }
      }
    }

  }
  response = {data: {saved: true, revision: ($revision + 1)}}
  history = 0
}
