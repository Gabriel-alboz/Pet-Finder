import unittest

from Pet_Finder.domain.matching import compatibility
from Pet_Finder.domain.adoption import authorize_transition, authorize_new_request, AdoptionPolicyError


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.preferences = dict(species=["CAO"], sizes=["PEQUENO"], energy_levels=["BAIXO"],
                                home_type="APARTAMENTO", has_children=True, has_other_animals=True,
                                age_ranges=["ADULTO"], preferred_uf="SP", preferred_city="Cidade")
        self.pet = dict(status="DISPONIVEL", species="CAO", size="PEQUENO", energy_level="BAIXO",
                        suitable_home_types=["APARTAMENTO"], compatible_children=True,
                        compatible_animals=True, age_range="ADULTO", uf="SP", city="Cidade")

    def test_total(self):
        r = compatibility(self.preferences, self.pet)
        self.assertEqual((r.score, r.coverage, r.eligible), (100, 100, True))

    def test_partial_and_none(self):
        self.pet["species"] = "GATO"
        self.assertEqual(compatibility(self.preferences, self.pet).score, 80)
        self.assertIsNone(compatibility({}, {"status": "DISPONIVEL"}).score)
        self.assertFalse(compatibility({}, {"status": "DISPONIVEL"}).eligible)

    def test_missing_evidence_reports_coverage(self):
        del self.pet["energy_level"]
        r = compatibility(self.preferences, self.pet)
        self.assertEqual((r.score, r.coverage), (100, 80))
        self.assertIn("Energia compatível com a rotina", r.unknown)
        self.pet["energy_level"] = "DESCONHECIDO"
        self.assertEqual(compatibility(self.preferences, self.pet).coverage, 80)

    def test_hard_blockers_override_score(self):
        for field, value in (("compatible_children", False), ("compatible_animals", False),
                              ("status", "ADOTADO"), ("status", None)):
            with self.subTest(field=field):
                pet = {**self.pet, field: value}
                self.assertFalse(compatibility(self.preferences, pet).eligible)

    def test_special_needs_and_unknown_not_invented(self):
        r = compatibility({**self.preferences, "accept_special_needs": False},
                          {**self.pet, "special_needs": True})
        self.assertFalse(r.eligible)
        r = compatibility(self.preferences, {**self.pet, "compatible_children": None})
        self.assertIn("Convivência com crianças", r.unknown)

    def test_incompatible_and_deterministic(self):
        p = {"species": ["GATO"]}
        a = {"status": "DISPONIVEL", "species": "CAO"}
        self.assertEqual(compatibility(p, a).score, 0)
        self.assertEqual(compatibility(p, a), compatibility(p, a))


class AdoptionTests(unittest.TestCase):
    def transition(self, **overrides):
        values = dict(actor_id=2, account_type="ONG", adopter_id=1, ngo_id=2,
                      current="PENDENTE", target="EM_ANALISE", pet_available=True)
        return authorize_transition(**{**values, **overrides})

    def test_valid_sequence_and_approval_is_not_completion(self):
        for current, target in (("PENDENTE", "EM_ANALISE"), ("EM_ANALISE", "APROVADA"),
                                ("APROVADA", "CONCLUIDA")):
            self.assertEqual(self.transition(current=current, target=target), target)
        with self.assertRaises(AdoptionPolicyError):
            self.transition(target="CONCLUIDA")

    def test_third_party_role_and_expired_status(self):
        for overrides in ({"actor_id": 3}, {"account_type": "admin"}, {"actor_id": True},
                          {"current": "CONCLUIDA"}, {"current": "CANCELADA"}):
            with self.assertRaises(AdoptionPolicyError):
                self.transition(**overrides)

    def test_adopter_cancellation_only(self):
        self.assertEqual(self.transition(actor_id=1, account_type="ADOTANTE", target="CANCELADA"), "CANCELADA")
        with self.assertRaises(AdoptionPolicyError):
            self.transition(actor_id=1, account_type="ADOTANTE", target="APROVADA")

    def test_unavailable_completion_and_duplicates(self):
        with self.assertRaises(AdoptionPolicyError):
            self.transition(current="APROVADA", target="CONCLUIDA", pet_available=False)
        base = dict(account_type="ADOTANTE", actor_id=1, pet_owner_id=2,
                    pet_available=True, has_active_request=False)
        self.assertTrue(authorize_new_request(**base))
        for changes in ({"has_active_request": True}, {"pet_available": False}, {"account_type": "ONG"}):
            with self.assertRaises(AdoptionPolicyError):
                authorize_new_request(**{**base, **changes})
