"""Bounded read-only NGO pet counters; no request totals inferred from a page."""
from pathlib import Path
from build_revision_candidates import HEADERS, ACTOR, check


def main():
    path = Path(__file__).resolve().parents[1] / "staging/xano-dashboard/api/pets/ngo_dashboard_GET.xs"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = HEADERS + ACTOR + check('$actor.account_type === "ONG"')
    counts = [("total_pets", None), ("available_pets", "DISPONIVEL"), ("adopted_pets", "ADOTADO"), ("archived_pets", "ARQUIVADO"), ("paused_pets", "PAUSADO")]
    for key, status in counts:
        condition = '' if status is None else ' && $db.pet_revision.fields.status == "' + status + '"'
        body += '''    db.query pet_revision {
      join = {newer: {table: "pet_revision", type: "left", where: $db.newer.pet_id == $db.pet_revision.pet_id && $db.newer.revision > $db.pet_revision.revision}}
      where = $db.newer.id == null && $db.pet_revision.owner_id == $auth.id''' + condition + '''
      return = {type: "count"}
    } as $''' + key + '\n'
    response = "{data: {" + ", ".join(key + ": $" + key for key, _ in counts) + "}}"
    path.write_text('''// LOCAL B READ CANDIDATE. Counts can span concurrent statements; client rejects inconsistent partitions.
query "ngo/dashboard" verb=GET {
  api_group = "Pets"
  auth = "user"
  input {}
  stack {
''' + body + '\n  }\n  response = ' + response + '\n  history = 0\n}\n', encoding="utf-8")
    print("Dashboard read candidate generated locally.")


if __name__ == "__main__":
    main()
