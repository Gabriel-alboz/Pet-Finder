import copy
import math
import unittest
from Pet_Finder.domain.pets import validate_pet, PetInputError, EDITABLE
from Pet_Finder.domain.quiz import validate_answers, preferences_from_answers, QuizInputError


def pet_fixture():
    return dict(name="Fixture", breed="", color="", description="Animal fixture", personality="",
                special_needs_description="", city="Cidade", uf="SP", species="CAO", sex="MACHO",
                age_range="ADULTO", size="PEQUENO", energy_level="BAIXO", status="PAUSADO",
                compatible_children=None, compatible_animals=None, vaccinated=None, neutered=None,
                dewormed=None, special_needs=None, age_months=None, weight_kg=None, suitable_home_types=[])


def quiz_fixture():
    return dict(species="CAO", size="PEQUENO", home_type="CASA", daily_time="1_A_3H",
                activity_level="MODERADO", age_range="ADULTO", personality="TRANQUILO",
                experience="ALGUMA", outdoor_space=True, has_children=False,
                has_other_animals=False, accept_special_needs=True, city="Cidade", uf="SP")


class PetQuizTests(unittest.TestCase):
    def test_pet_unknown_attributes_remain_unknown(self):
        p = pet_fixture()
        self.assertEqual(set(p), EDITABLE)
        self.assertIsNone(validate_pet(p)["vaccinated"])
        self.assertIsNone(validate_pet(p)["compatible_children"])

    def test_pet_forged_fields_and_adopted_status_rejected(self):
        for change in ({"owner_id": 1}, {"role": "admin"}, {"status": "ADOTADO"},
                       {"weight_kg": float("nan")}, {"age_months": True},
                       {"compatible_children": "true"}, {"uf": "ZZ"}):
            with self.assertRaises(PetInputError):
                validate_pet({**pet_fixture(), **change})

    def test_pet_limits_and_home_types(self):
        for changes in ({"name": "x" * 121}, {"description": ""}, {"age_months": -1},
                        {"weight_kg": 0}, {"suitable_home_types": ["CASA", "CASA"]},
                        {"suitable_home_types": ["inventado"]}):
            with self.assertRaises(PetInputError):
                validate_pet({**pet_fixture(), **changes})

    def test_quiz_validation_and_preference_mapping(self):
        a = quiz_fixture()
        self.assertEqual(validate_answers(a), a)
        prefs = preferences_from_answers(a)
        self.assertEqual(prefs["energy_levels"], ["MODERADO"])
        self.assertEqual(prefs["species"], ["CAO"])
        self.assertFalse(prefs["has_children"])

    def test_quiz_no_preference_is_missing_not_incompatibility(self):
        prefs = preferences_from_answers({**quiz_fixture(), "species": "SEM_PREFERENCIA"})
        self.assertEqual(prefs["species"], [])

    def test_quiz_rejects_unknown_incomplete_and_wrong_types(self):
        for changes in ({"role": "ONG"}, {"has_children": "false"}, {"uf": "ZZ"},
                        {"experience": "inventado"}, {"city": ""}):
            with self.assertRaises(QuizInputError):
                validate_answers({**quiz_fixture(), **changes})
        with self.assertRaises(QuizInputError):
            validate_answers({})

    def test_input_objects_are_not_mutated(self):
        for source, fn in ((pet_fixture(), validate_pet), (quiz_fixture(), preferences_from_answers)):
            original = copy.deepcopy(source)
            fn(source)
            self.assertEqual(source, original)
