"""Local constraint model only; does not certify Xano runtime/isolation."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import time
from threading import Barrier
import unittest
from uuid import uuid4

from Pet_Finder.domain.revisions import initial_state, apply_command, public_pet, own_requests, RevisionConflict, AggregateError
from Pet_Finder.domain.adoption import AdoptionPolicyError
from test_pet_quiz_contracts import pet_fixture


class RevisionTests(unittest.TestCase):
    def test_capacity_does_not_freeze_existing_adoption_lifecycle(self):
        state, keys = self.approved()
        state["revision"] = 200
        with self.assertRaises(AggregateError):
            apply_command(state, actor_id=40, account_type="ADOTANTE", expected_revision=200,
                          action="CREATE_REQUEST", payload={"request_id": str(uuid4()), "message": "Fixture"})
        result = apply_command(state, actor_id=10, account_type="ONG", expected_revision=200,
                               action="TRANSITION_REQUEST", payload={"request_id": keys[0], "target": "CONCLUIDA"})
        self.assertEqual(result["fields"]["status"], "ADOTADO")
        self.assertEqual([h["status"] for h in result["requests"][keys[0]]["history"]], ["PENDENTE", "EM_ANALISE", "APROVADA", "CONCLUIDA"])
        self.assertEqual(result["requests"][keys[1]]["history"][-1]["status"], "RECUSADA")

    def test_capacity_allows_one_archive_without_unbounded_reopens(self):
        state = self.initial()
        state["revision"] = 200
        result = apply_command(state, actor_id=10, account_type="ONG", expected_revision=200,
                               action="EDIT_PET", payload={**state["fields"], "status": "ARQUIVADO"})
        with self.assertRaises(AggregateError):
            apply_command(result, actor_id=10, account_type="ONG", expected_revision=201,
                          action="EDIT_PET", payload={**result["fields"], "status": "DISPONIVEL"})

    def test_conversation_start_competes_with_request_cancellation(self):
        state, keys = self.approved()
        operations = [dict(actor_id=10, account_type="ONG", action="START_CONVERSATION", payload={"request_id": keys[0]}),
                      dict(actor_id=20, account_type="ADOTANTE", action="TRANSITION_REQUEST", payload={"request_id": keys[0], "target": "CANCELADA"})]
        # Same local constraint model; this does not certify Xano transactions.
        latest = self.race(state, operations)
        self.assertEqual(latest["revision"], state["revision"] + 1)
    def initial(self):
        return initial_state(1, 10, {**pet_fixture(), "status": "DISPONIVEL"})

    def approved(self):
        state = self.initial()
        keys = [str(uuid4()), str(uuid4())]
        for actor, key in zip((20,30), keys):
            state = apply_command(state, actor_id=actor, account_type="ADOTANTE", expected_revision=state["revision"],
                                  action="CREATE_REQUEST", payload={"request_id": key, "message": "Fixture"})
            for target in ("EM_ANALISE", "APROVADA"):
                state = apply_command(state, actor_id=10, account_type="ONG", expected_revision=state["revision"],
                                      action="TRANSITION_REQUEST", payload={"request_id": key, "target": target})
        return state, keys

    def race(self, initial, operations):
        # A keeper preserves the shared in-memory database across worker connections.
        # No filesystem permissions or temporary SQLite handles are involved.
        path = "file:petfinder-" + uuid4().hex + "?mode=memory&cache=shared"
        with closing(sqlite3.connect(path, uri=True, isolation_level=None)) as keeper:
            with closing(sqlite3.connect(path, uri=True, isolation_level=None)) as db:
                db.execute("CREATE TABLE revisions (pet_id INTEGER, revision INTEGER, snapshot TEXT, UNIQUE(pet_id, revision))")
                db.execute("INSERT INTO revisions VALUES (?,?,?)", (1, initial["revision"], json.dumps(initial)))
            barrier = Barrier(len(operations))
            def worker(operation):
                with closing(sqlite3.connect(path, uri=True, isolation_level=None)) as db:
                    current = json.loads(db.execute("SELECT snapshot FROM revisions ORDER BY revision DESC LIMIT 1").fetchone()[0])
                    candidate = apply_command(current, expected_revision=current["revision"], **operation)
                    barrier.wait(timeout=10)
                    for attempt in range(100):
                        try:
                            db.execute("INSERT INTO revisions VALUES (?,?,?)", (1, candidate["revision"], json.dumps(candidate)))
                            return True
                        except sqlite3.IntegrityError:
                            return False
                        except sqlite3.OperationalError as error:
                            if "locked" not in str(error):
                                raise
                            # Retry this exact INSERT, never recompute a new version.
                            time.sleep(0.002)
                    raise AssertionError("Local constraint test timed out")
            with ThreadPoolExecutor(max_workers=len(operations)) as pool:
                outcomes = list(pool.map(worker, operations))
            with closing(sqlite3.connect(path, uri=True, isolation_level=None)) as db:
                final = json.loads(db.execute("SELECT snapshot FROM revisions ORDER BY revision DESC LIMIT 1").fetchone()[0])
            self.assertEqual(outcomes.count(True), 1)
            return final

    def test_two_pet_edits_have_one_winner(self):
        state = self.initial()
        operations = [dict(actor_id=10, account_type="ONG", action="EDIT_PET",
                           payload={**state["fields"], "name": name}) for name in ("Fixture A", "Fixture B")]
        final = self.race(state, operations)
        self.assertEqual(final["revision"], 1)
        self.assertIn(final["fields"]["name"], ("Fixture A", "Fixture B"))

    def test_two_completions_cannot_both_succeed(self):
        state, keys = self.approved()
        operations = [dict(actor_id=10, account_type="ONG", action="TRANSITION_REQUEST",
                           payload={"request_id": key, "target": "CONCLUIDA"}) for key in keys]
        final = self.race(state, operations)
        self.assertEqual(final["fields"]["status"], "ADOTADO")
        self.assertEqual(sum(r["status"] == "CONCLUIDA" for r in final["requests"].values()), 1)
        self.assertEqual(sum(r["status"] == "RECUSADA" for r in final["requests"].values()), 1)
        with self.assertRaises(AggregateError):
            apply_command(final, actor_id=10, account_type="ONG", expected_revision=final["revision"],
                          action="EDIT_PET", payload=state["fields"])

    def test_cancel_vs_completion_preserves_one_consistent_state(self):
        state, keys = self.approved()
        operations = [dict(actor_id=20, account_type="ADOTANTE", action="TRANSITION_REQUEST", payload={"request_id": keys[0], "target": "CANCELADA"}),
                      dict(actor_id=10, account_type="ONG", action="TRANSITION_REQUEST", payload={"request_id": keys[0], "target": "CONCLUIDA"})]
        final = self.race(state, operations)
        winner = final["requests"][keys[0]]["status"]
        self.assertIn(winner, ("CANCELADA", "CONCLUIDA"))
        self.assertEqual(final["fields"]["status"], "ADOTADO" if winner == "CONCLUIDA" else "DISPONIVEL")

    def test_stale_version_duplicates_and_third_party_rejected(self):
        state, keys = self.approved()
        before = deepcopy(state)
        with self.assertRaises(RevisionConflict):
            apply_command(state, actor_id=10, account_type="ONG", expected_revision=0, action="EDIT_PET", payload=state["fields"])
        with self.assertRaises(AdoptionPolicyError):
            apply_command(state, actor_id=20, account_type="ADOTANTE", expected_revision=state["revision"],
                          action="CREATE_REQUEST", payload={"request_id": str(uuid4()), "message": "Fixture"})
        with self.assertRaises(AggregateError):
            apply_command(state, actor_id=11, account_type="ONG", expected_revision=state["revision"], action="EDIT_PET", payload=state["fields"])
        self.assertEqual(state, before)

    def test_public_projection_excludes_private_requests(self):
        state, _ = self.approved()
        self.assertNotIn("requests", public_pet(state))
        self.assertNotIn("message", public_pet(state))
        self.assertEqual(len(own_requests(state,20,"ADOTANTE")),1)
        self.assertEqual(own_requests(state,40,"ADOTANTE"),[])
        with self.assertRaises(AggregateError):
            own_requests(state,11,"ONG")
