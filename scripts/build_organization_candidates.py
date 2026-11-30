"""Explicit public NGO projection. No copying of private user data or remote I/O."""
from pathlib import Path
from build_revision_candidates import HEADERS, ACTOR, pet_projection, PAGING
from build_communication_candidates import DOCUMENT_REGEX

ROOT = Path(__file__).resolve().parents[1] / "staging/xano-organizations"
COUNT = '''        db.query pet_revision {
          join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
          where = $db.newer.id == null && $db.pet_revision.owner_id == $row.owner_id && $db.pet_revision.fields.status == "DISPONIVEL"
          return = {type: "count"}
        } as $available
'''
PROJECT = '{id: $row.owner_id, name: $row.fields.name, description: $row.fields.description, city: $row.fields.city, uf: $row.fields.uf, public_phone: $row.fields.public_phone, public_email: $row.fields.public_email, available_pets: $available}'


def main():
    (ROOT / "table").mkdir(parents=True, exist_ok=True)
    folder = ROOT / "api/organizations"
    folder.mkdir(parents=True, exist_ok=True)
    (ROOT / "table/ngo_public_revision.xs").write_text('''// LOCAL B CANDIDATE. Explicit opt-in only. No data is copied from user.
table ngo_public_revision {
  auth = false
  schema {
    int id
    int owner_id { table = "user" }
    int revision filters=min:0
    // Writers must supply published explicitly; reads require published == true.
    bool published?
    timestamp created_at?=now
    json fields
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "owner_id"}, {name: "revision"}]}
  ]
}
''', encoding="utf-8")
    (folder / "organizations.xs").write_text('api_group Organizations {\n  swagger = {active: false}\n}\n', encoding="utf-8")
    listing = '''    var $cursor { value = $input.cursor == 0 ? null : $input.cursor }
    db.query ngo_public_revision {
      join = {newer: {table: "ngo_public_revision", type: "left", where: $db.newer.owner_id == $db.ngo_public_revision.owner_id && $db.newer.revision > $db.ngo_public_revision.revision}}
      where = $db.newer.id == null && $db.ngo_public_revision.published == true && $db.ngo_public_revision.owner_id <? $cursor && $db.ngo_public_revision.fields.name includes? $input.name && $db.ngo_public_revision.fields.city ==? $input.city && $db.ngo_public_revision.fields.uf ==? $input.uf
      sort = {owner_id: "desc"}
      return = {type: "list", paging: {page: 1, per_page: 21, totals: false}}
      output = ["items.owner_id", "items.fields"]
    } as $result
    var $items { value = [] }
    var $processed { value = 0 }
    var $last_cursor { value = 0 }
    foreach ($result.items) {
      each as $row {
        conditional {
          if ($processed < 20) {
''' + COUNT + '''            var.update $processed { value = $processed + 1 }
            var.update $last_cursor { value = $row.owner_id }
            conditional {
              if (!$input.available_only || $available > 0) {
                var.update $items { value = $items|push:''' + PROJECT + ''' }
              }
            }
          }
        }
      }
    }
    var $has_more { value = ($result.items|count) > 20 }
    var $next_cursor { value = $has_more ? $last_cursor : null }
'''
    detail = '''    db.query ngo_public_revision {
      where = $db.ngo_public_revision.owner_id == $input.ngo_id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["owner_id", "published", "fields"]
    } as $row
    precondition ($row != null && $row.published == true) {
      error_type = "notfound"
      error = "Organizacao indisponivel."
    }
''' + COUNT
    for route, file, inputs, stack, response in [
        ("organizations", "organizations_GET.xs", 'int cursor?=0 filters=min:0\n    bool available_only?=false\n    text? name? filters=trim\n    text? city? filters=trim\n    text? uf? filters=trim|upper', listing, '{data: {items: $items, has_more: $has_more, next_cursor: $next_cursor}}'),
        ("organizations/{ngo_id}", "organization_GET.xs", 'int ngo_id filters=min:1', detail, '{data: ' + PROJECT + '}')]:
        (folder / file).write_text(f'// LOCAL B CANDIDATE ONLY; no private profile projection.\nquery "{route}" verb=GET {{\n  api_group = "Organizations"\n  auth = "user"\n  input {{\n    {inputs}\n  }}\n  stack {{\n{HEADERS}{ACTOR}{stack}\n  }}\n  response = {response}\n  history = 0\n}}\n', encoding="utf-8")
    related = detail.removesuffix(COUNT) + '''    db.query pet_revision {
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = $db.newer.id == null && $db.pet_revision.owner_id == $input.ngo_id && $db.pet_revision.fields.status == "DISPONIVEL"
      sort = {pet_id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.pet_id", "items.owner_id", "items.revision", "items.fields"]
    } as $result
    var $items { value = $result.items|map:''' + pet_projection('$$.fields', '$$.pet_id', '$$.owner_id', '$$.revision') + ''' }
'''
    (folder / "organization_pets_GET.xs").write_text('''// LOCAL B CANDIDATE. Only available pets of an explicitly published organization.
query "organizations/{ngo_id}/pets" verb=GET {
  api_group = "Organizations"
  auth = "user"
  input {
    int ngo_id filters=min:1
''' + PAGING + '''  }
  stack {
''' + HEADERS + ACTOR + related + '''  }
  response = {data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}}
  history = 0
}
''', encoding="utf-8")
    own = '''    precondition ($actor.account_type === "ONG") { error_type = "accessdenied"
      error = "Operacao nao autorizada." }
    db.query ngo_public_revision {
      where = $db.ngo_public_revision.owner_id == $auth.id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["revision", "published", "fields"]
    } as $current
    var $revision { value = $current == null ? -1 : $current.revision }
'''
    public_fields = "{name: $input.name, description: $input.description, city: $input.city, uf: $input.uf, public_phone: $input.public_phone, public_email: $input.public_email}"
    validation = '''    precondition ($input.expected_revision == $revision) { error_type = "inputerror"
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
        precondition (!("__DOCUMENT_PATTERN__"|regex_matches:$text)) { error_type = "inputerror"
          error = "Nao inclua documentos em textos publicos." }
      }
    }
'''.replace("__DOCUMENT_PATTERN__", DOCUMENT_REGEX)
    saving = validation + '''    try_catch {
      try {
        db.add ngo_public_revision {
          data = {owner_id: $auth.id, revision: ($revision + 1), published: $input.published, created_at: now, fields: ''' + public_fields + '''}
        } as $accepted
      }
      catch {
        throw { name = "inputerror"
          value = "Nao foi possivel aceitar; consulte antes de repetir." }
      }
    }
'''
    loaded = '''    var $data { value = {revision: -1, published: false, fields: {name: "", description: "", city: "", uf: "", public_phone: "", public_email: ""}} }
    conditional {
      if ($current != null) {
        var.update $data { value = {revision: $current.revision, published: $current.published, fields: {name: $current.fields.name, description: $current.fields.description, city: $current.fields.city, uf: $current.fields.uf, public_phone: $current.fields.public_phone, public_email: $current.fields.public_email}} }
      }
    }
'''
    for verb, inputs, stack, response in [
        ("GET", "", own + loaded, '{data: $data}'),
        ("PUT", 'int expected_revision filters=min:-1\n    bool published\n    text name filters=trim\n    text description filters=trim\n    text city filters=trim\n    text uf filters=trim|upper\n    text public_phone filters=trim\n    text public_email filters=trim|lower', own + saving, '{data: {saved: true, revision: ($revision + 1)}}')]:
        (folder / ("public_profile_" + verb + ".xs")).write_text(f'// LOCAL B CANDIDATE. PUT withheld pending native uniqueness tests.\nquery "ngo/public-profile" verb={verb} {{\n  api_group = "Organizations"\n  auth = "user"\n  input {{\n    {inputs}\n  }}\n  stack {{\n{HEADERS}{ACTOR}{stack}\n  }}\n  response = {response}\n  history = 0\n}}\n', encoding="utf-8")
    print("Organization projection sources generated locally.")


if __name__ == "__main__":
    main()
