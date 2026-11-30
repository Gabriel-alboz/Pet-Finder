"""Build review-only Xano candidates. Never connects to or publishes to Xano."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "staging/xano-revisions/api"

HEADERS = '''    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    util.set_header {
      value = "Vary: Authorization"
      duplicates = "append"
    }
'''
ACTOR = '''    db.get user {
      field_name = "id"
      field_value = $auth.id
      output = ["id", "account_type"]
    } as $actor
    precondition ($actor != null && ($actor.account_type === "ADOTANTE" || $actor.account_type === "ONG")) {
      error_type = "accessdenied"
      error = "Operacao nao autorizada."
    }
'''
CURRENT = '''    db.get pet {
      field_name = "id"
      field_value = $input.pet_id
      output = ["id", "owner_id"]
    } as $root
    precondition ($root != null) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
    db.query pet_revision {
      where = $db.pet_revision.pet_id == $input.pet_id
      sort = {revision: "desc"}
      return = {type: "single"}
      output = ["pet_id", "owner_id", "revision", "fields", "requests"]
    } as $current
    precondition ($current != null && $current.owner_id == $root.owner_id) {
      error_type = "notfound"
      error = "Animal indisponivel."
    }
'''
VERSION = '''    precondition ($current.revision == $input.expected_revision) {
      error_type = "inputerror"
      error = "Animal alterado; consulte novamente."
    }
'''
PAGING = "    int page?=1 filters=min:1\n    int per_page?=20 filters=min:1|max:20\n"
FIELDS = "age_months age_range breed city color compatible_animals compatible_children description dewormed energy_level name neutered personality sex size special_needs special_needs_description species status suitable_home_types uf vaccinated weight_kg".split()


def pet_projection(fields, pet_id, owner_id, revision):
    """Closed response projection; JSON storage is never a response contract."""
    return "{" + ", ".join(["id: " + pet_id, "owner_id: " + owner_id,
                             "revision: " + revision] +
                            [key + ": " + fields + "." + key for key in FIELDS]) + "}"


def check(condition, message="Operacao nao autorizada.", error_type="accessdenied"):
    return f'    precondition ({condition}) {{\n      error_type = "{error_type}"\n      error = "{message}"\n    }}\n'


def endpoint(group, name, route, verb, inputs, body, response):
    folder = OUT / group.lower()
    folder.mkdir(parents=True, exist_ok=True)
    text = ('// REVIEW CANDIDATE ONLY. Requires B/D approval and Xano constraint/runtime tests.\n'
            f'query "{route}" verb={verb} {{\n  api_group = "{group}"\n  auth = "user"\n'
            f'  input {{\n{inputs}\n  }}\n  stack {{\n{HEADERS}{ACTOR}{body}\n  }}\n'
            f'  response = {response}\n  history = 0\n}}\n')
    (folder / name).write_text(text, encoding="utf-8")


def insert_revision(fields="$fields", requests="$requests"):
    return '''        db.add pet_revision {
          data = {pet_id: $input.pet_id, owner_id: $root.owner_id, actor_id: $auth.id,
            revision: ($input.expected_revision + 1), created_at: now,
            fields: ''' + fields + ", requests: " + requests + '''}
        } as $accepted
'''


def guarded_insert(extra=""):
    # There are no logical checks after the first write. The conflict is a
    # database uniqueness error, not a Python lock or a conditional rollback.
    return '''    try_catch {
      try {
        db.transaction {
          stack {
''' + insert_revision() + extra + '''          }
        }
      }
      catch {
        throw {
          name = "inputerror"
          value = "Nao foi possivel aceitar a alteracao. Consulte novamente."
        }
      }
    }
'''


def main():
    # Reuse the already-reviewed complete pet input and validation allowlists.
    source = (ROOT / "xano/api/pets/ngo_pets_POST.xs").read_text(encoding="utf-8")
    inputs = source.split("  input {\n", 1)[1].split("\n  }\n  stack", 1)[0]
    validation = source[source.index("    precondition (($input.breed"):source.index("    db.add pet {")] if "    precondition (($input.breed" in source else ""
    # The generated source follows TEXT_LIMITS insertion order (name first).
    start = source.index("    precondition (($input.name|strlen) <=")
    validation = source[start:source.index("    db.add pet {")]
    ngo = check('$actor.account_type === "ONG"')
    fields = "{" + ", ".join(k + ": $input." + k for k in FIELDS) + "}"
    edit = ngo + CURRENT + check("$root.owner_id == $auth.id") + VERSION
    edit += check('$current.fields.status != "ADOTADO"', "Adocao concluida; registro protegido.")
    edit += check('$current.revision < 200 || ($input.status === "ARQUIVADO" && $current.fields.status != "ARQUIVADO")', "Limite de novas alteracoes atingido; solicitacoes existentes continuam disponiveis.", "inputerror")
    edit += validation + "    var $fields { value = " + fields + " }\n"
    edit += "    var $requests { value = $current.requests }\n" + guarded_insert()
    endpoint("Pets", "ngo_pet_PATCH.xs", "ngo/pets/{pet_id}", "PATCH",
             "    int pet_id\n    int expected_revision filters=min:0\n" + inputs, edit,
             '{data: {id: $input.pet_id, revision: ($input.expected_revision + 1)}}')

    create = ngo + validation + "    var $fields { value = " + fields + " }\n"
    create += '''    var $pet_id { value = 0 }
    db.transaction {
      stack {
        db.add pet {
          data = {owner_id: $auth.id, created_at: now, updated_at: now, ''' + ", ".join(k + ": $input." + k for k in FIELDS) + '''}
        } as $root
        db.add pet_revision {
          data = {pet_id: $root.id, owner_id: $auth.id, actor_id: $auth.id,
                  revision: 0, created_at: now, fields: $fields, requests: {}}
        } as $accepted
        var.update $pet_id { value = $root.id }
      }
    }
'''
    endpoint("Pets", "ngo_pets_POST.xs", "ngo/pets", "POST", inputs, create, '{data: {id: $pet_id, revision: 0}}')

    endpoint("Pets", "pet_GET.xs", "pets/{pet_id}", "GET", "    int pet_id", CURRENT.replace(', "requests"', '') +
             check('$current.fields.status == "DISPONIVEL" || ($actor.account_type === "ONG" && $root.owner_id == $auth.id)',
                   "Animal indisponivel.", "notfound"),
             '{data: ' + pet_projection('$current.fields', '$input.pet_id', '$root.owner_id', '$current.revision') + '}')

    for own in (False, True):
        filters = "" if own else "\n".join("    text? " + k + "? filters=trim" for k in ("name", "species", "breed", "sex", "size", "age_range", "city", "uf", "energy_level"))
        where = "$db.newer.id == null"
        if own:
            where += " && $db.pet_revision.owner_id == $auth.id"
        else:
            where += ' && $db.pet_revision.fields.status == "DISPONIVEL"'
            for k in ("name", "species", "breed", "sex", "size", "age_range", "city", "uf", "energy_level"):
                where += " && $db.pet_revision.fields." + k + (" includes? " if k in {"name", "breed"} else " ==? ") + "$input." + k
            for k in ("compatible_children", "compatible_animals"):
                filters += "\n    bool? " + k + "?"
                where += " && $db.pet_revision.fields." + k + " ==? $input." + k
        query = (ngo if own else "") + '''    db.query pet_revision {
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = ''' + where + '''
      sort = {created_at: "desc", pet_id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "pageTotal", "items.pet_id", "items.owner_id", "items.revision", "items.fields"]
    } as $result
    var $items { value = $result.items|map:''' + pet_projection('$$.fields', '$$.pet_id', '$$.owner_id', '$$.revision') + ''' }
'''
        endpoint("Pets", "ngo_pets_GET.xs" if own else "pets_GET.xs", "ngo/pets" if own else "pets", "GET",
                 PAGING + filters, query, '{data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}}')

    request = check('$actor.account_type === "ADOTANTE"') + CURRENT + VERSION
    request += check('$root.owner_id != $auth.id && $current.fields.status == "DISPONIVEL"', "Solicitacao indisponivel.")
    request += check('($input.message|strlen) > 0 && ($input.message|strlen) <= 1000', "Confira a apresentacao.", "inputerror")
    request += '''    var $active { value = false }
    var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
    foreach ($current.requests|values) {
      each as $entry {
        conditional {
          if ($entry.adopter_id == $auth.id && ($active_statuses|some:$$ === $entry.status)) {
            var.update $active { value = true }
          }
        }
      }
    }
''' + check('!$active && ($current.requests|keys|count) < 100', "Solicitacao indisponivel.") + '''    security.create_uuid as $request_id
    var $fields { value = $current.fields }
    var $requests { value = $current.requests|set:$request_id:{adopter_id: $auth.id, status: "PENDENTE", message: $input.message, created_at: now, updated_at: now, history: [{status: "PENDENTE", changed_at: now, actor_type: "ADOTANTE"}]} }
'''
    request += check('$current.revision < 200', "Limite de novas alteracoes atingido; solicitacoes existentes continuam disponiveis.", "inputerror")
    request += guarded_insert('''        db.add adoption_request_index {
          data = {request_id: $request_id, pet_id: $input.pet_id, adopter_id: $auth.id, ngo_id: $root.owner_id, created_at: now}
        } as $routing
        db.add notification {
          data = {event_key: ("request:"|concat:$request_id|concat:":"|concat:(($input.expected_revision + 1)|to_text)), recipient_id: $root.owner_id, kind: "NOVA_SOLICITACAO", request_id: $request_id}
        } as $notice
''')
    endpoint("Adoptions", "requests_POST.xs", "pets/{pet_id}/requests", "POST",
             "    int pet_id\n    int expected_revision filters=min:0\n    text message filters=trim", request,
             '{data: {id: $request_id, pet_id: $input.pet_id, revision: ($input.expected_revision + 1)}}')

    transition = CURRENT + VERSION + '''    var $request { value = $current.requests|get:$input.request_id:null }
''' + check('$request != null && (($actor.account_type === "ONG" && $root.owner_id == $auth.id) || ($actor.account_type === "ADOTANTE" && $request.adopter_id == $auth.id))', "Solicitacao indisponivel.", "notfound") + '''    var $allowed { value = false }
    conditional {
      if ($actor.account_type === "ADOTANTE") {
        var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
        var.update $allowed { value = ($input.target === "CANCELADA" && ($active_statuses|some:$$ === $request.status)) }
      }
      else {
        var.update $allowed { value = (($request.status === "PENDENTE" && ($input.target === "EM_ANALISE" || $input.target === "RECUSADA")) || ($request.status === "EM_ANALISE" && ($input.target === "APROVADA" || $input.target === "RECUSADA")) || ($request.status === "APROVADA" && ($input.target === "CONCLUIDA" || $input.target === "RECUSADA"))) }
      }
    }
''' + check('$allowed', "Transicao nao autorizada.") + check('($input.target != "APROVADA" && $input.target != "CONCLUIDA") || $current.fields.status == "DISPONIVEL"', "Animal indisponivel.") + '''    var $fields { value = $current.fields }
    var $requests { value = $current.requests|set:$input.request_id:($request|set:"status":$input.target|set:"updated_at":now|set:"history":($request.history|push:{status: $input.target, changed_at: now, actor_type: $actor.account_type})) }
    conditional {
      if ($input.target === "CONCLUIDA") {
        var.update $fields { value = $fields|set:"status":"ADOTADO" }
        var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
        foreach ($requests|keys) {
          each as $key {
            var $entry { value = $requests|get:$key:null }
            conditional {
              if ($key != $input.request_id && ($active_statuses|some:$$ === $entry.status)) {
                var.update $requests { value = $requests|set:$key:($entry|set:"status":"RECUSADA"|set:"updated_at":now|set:"history":($entry.history|push:{status: "RECUSADA", changed_at: now, actor_type: "ONG"})) }
              }
            }
          }
        }
      }
    }
''' + '''    var $recipient { value = $actor.account_type === "ONG" ? $request.adopter_id : $root.owner_id }
    var $notification_kind { value = $input.target === "CANCELADA" ? "SOLICITACAO_CANCELADA" : $input.target }
    var $notices { value = [{request_id: $input.request_id, recipient_id: $recipient, kind: $notification_kind}] }
    conditional {
      if ($input.target === "CONCLUIDA") {
        foreach ($current.requests|keys) {
          each as $key {
            var $entry { value = $current.requests|get:$key:null }
            var $active_statuses { value = ["PENDENTE", "EM_ANALISE", "APROVADA"] }
            conditional {
              if ($key != $input.request_id && ($active_statuses|some:$$ === $entry.status)) {
                var.update $notices { value = $notices|push:{request_id: $key, recipient_id: $entry.adopter_id, kind: "RECUSADA"} }
              }
            }
          }
        }
      }
    }
''' + guarded_insert('''        foreach ($notices) {
          each as $notice {
            db.add notification {
              data = {event_key: ("request:"|concat:$notice.request_id|concat:":"|concat:(($input.expected_revision + 1)|to_text)), recipient_id: $notice.recipient_id, kind: $notice.kind, request_id: $notice.request_id}
            } as $notification
          }
        }
''')
    endpoint("Adoptions", "request_PATCH.xs", "requests/{request_id}", "PATCH",
             "    text request_id\n    int pet_id\n    int expected_revision filters=min:0\n    text target", transition,
             '{data: {id: $input.request_id, pet_id: $input.pet_id, revision: ($input.expected_revision + 1)}}')
    history = CURRENT + '''    var $request { value = $current.requests|get:$input.request_id:null }
''' + check('$request != null && (($actor.account_type === "ONG" && $root.owner_id == $auth.id) || ($actor.account_type === "ADOTANTE" && $request.adopter_id == $auth.id))', "Solicitacao indisponivel.", "notfound")
    endpoint("Adoptions", "request_history_GET.xs", "requests/{request_id}/history", "GET",
             "    uuid request_id\n    int pet_id", history, '{data: {items: ($request.history|map:{status: $$.status, changed_at: $$.changed_at, actor_type: $$.actor_type})}}')

    # Route by immutable parties, then read authoritative current status per row.
    listing = '''    db.query adoption_request_index {
      where = ($actor.account_type == "ADOTANTE" && $db.adoption_request_index.adopter_id == $auth.id) || ($actor.account_type == "ONG" && $db.adoption_request_index.ngo_id == $auth.id)
      sort = {created_at: "desc", id: "desc"}
      return = {type: "list", paging: {page: $input.page, per_page: $input.per_page, totals: true}}
      output = ["curPage", "nextPage", "itemsTotal", "items.request_id", "items.pet_id", "items.adopter_id", "items.ngo_id"]
    } as $result
    var $items { value = [] }
    foreach ($result.items) {
      each as $row {
        db.query pet_revision {
          where = $db.pet_revision.pet_id == $row.pet_id
          sort = {revision: "desc"}
          return = {type: "single"}
          output = ["owner_id", "revision", "fields", "requests"]
        } as $current
        var $request { value = $current.requests|get:$row.request_id:null }
        precondition ($request != null && $request.adopter_id == $row.adopter_id && $current.owner_id == $row.ngo_id) {
          error_type = "notfound"
          error = "Solicitacao indisponivel."
        }
        var.update $items { value = $items|push:{id: $row.request_id, pet_id: $row.pet_id, pet_name: $current.fields.name, status: $request.status, message: $request.message, revision: $current.revision, created_at: $request.created_at, updated_at: $request.updated_at} }
      }
    }
'''
    endpoint("Adoptions", "requests_GET.xs", "requests", "GET", PAGING, listing,
             '{data: {items: $items, curPage: $result.curPage, nextPage: $result.nextPage, itemsTotal: $result.itemsTotal}}')
    for group in ("Pets", "Adoptions"):
        (OUT / group.lower() / (group.lower() + ".xs")).write_text('api_group "' + group + '" {\n  tags = ["pet-finder:revision-candidate"]\n}\n', encoding="utf-8")
    print("Revisões B/D geradas apenas em staging/xano-revisions; nenhuma chamada remota.")


if __name__ == "__main__":
    main()
