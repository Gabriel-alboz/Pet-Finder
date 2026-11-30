// Emergency write-disable candidate; requires selective rollback authorization.
query "account/profile" verb=PATCH {
  api_group = "Authentication"
  auth = "user"
  input {}
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    precondition (false) {
      error_type = "accessdenied"
      error = "Atualizacao temporariamente indisponivel."
    }
  }
  response = null
  history = 0
}
