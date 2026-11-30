"""Versioned quiz answers; optional catalog access does not depend on this module."""
from Pet_Finder.domain.profile_validation import UFS

QUIZ_VERSION = 1
CHOICES = {
    "species": {"CAO", "GATO", "OUTRO", "SEM_PREFERENCIA"},
    "size": {"PEQUENO", "MEDIO", "GRANDE", "SEM_PREFERENCIA"},
    "home_type": {"APARTAMENTO", "CASA", "SITIO"},
    "daily_time": {"ATE_1H", "1_A_3H", "MAIS_3H"},
    "activity_level": {"BAIXO", "MODERADO", "ALTO"},
    "age_range": {"FILHOTE", "ADULTO", "IDOSO", "SEM_PREFERENCIA"},
    "personality": {"TRANQUILO", "BRINCALHAO", "INDEPENDENTE", "SEM_PREFERENCIA"},
    "experience": {"PRIMEIRA_ADOCAO", "ALGUMA", "EXPERIENTE"},
}
FLAGS = {"outdoor_space", "has_children", "has_other_animals", "accept_special_needs"}
FIELDS = set(CHOICES) | FLAGS | {"city", "uf"}


class QuizInputError(ValueError):
    pass


def validate_answers(answers):
    if not isinstance(answers, dict) or set(answers) != FIELDS:
        raise QuizInputError("Responda todas as perguntas do quiz.")
    for key, allowed in CHOICES.items():
        if not isinstance(answers[key], str) or answers[key] not in allowed:
            raise QuizInputError("Confira a resposta " + key + ".")
    if any(type(answers[k]) is not bool for k in FLAGS):
        raise QuizInputError("Confira as respostas de convivência.")
    city, uf = answers["city"], answers["uf"]
    if not isinstance(city, str) or not city.strip() or len(city.strip()) > 120 or not isinstance(uf, str) or uf.upper() not in UFS - {""}:
        raise QuizInputError("Confira sua localização.")
    return {**answers, "city": city.strip(), "uf": uf.upper()}


def preferences_from_answers(answers):
    a = validate_answers(answers)
    # No invented behavioral attributes: activity is an explicit preference, not
    # inferred from residence or experience. Other answers remain for explanation.
    return {
        "species": [] if a["species"] == "SEM_PREFERENCIA" else [a["species"]],
        "sizes": [] if a["size"] == "SEM_PREFERENCIA" else [a["size"]],
        "age_ranges": [] if a["age_range"] == "SEM_PREFERENCIA" else [a["age_range"]],
        "energy_levels": [a["activity_level"]], "home_type": a["home_type"],
        "has_children": a["has_children"], "has_other_animals": a["has_other_animals"],
        "accept_special_needs": a["accept_special_needs"],
        "preferred_city": a["city"], "preferred_uf": a["uf"],
    }
