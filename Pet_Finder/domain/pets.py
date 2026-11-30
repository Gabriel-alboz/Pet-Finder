"""Canonical staged pet input contract; backend must independently enforce it."""
from Pet_Finder.domain.profile_validation import UFS

TEXT_LIMITS = {"name": 120, "breed": 120, "color": 80, "description": 3000,
               "personality": 1000, "special_needs_description": 1000, "city": 120}
ENUMS = {
    "species": {"CAO", "GATO", "OUTRO"},
    "sex": {"MACHO", "FEMEA", "DESCONHECIDO"},
    "age_range": {"FILHOTE", "ADULTO", "IDOSO", "DESCONHECIDO"},
    "size": {"PEQUENO", "MEDIO", "GRANDE", "DESCONHECIDO"},
    "energy_level": {"BAIXO", "MODERADO", "ALTO", "DESCONHECIDO"},
    "status": {"DISPONIVEL", "PAUSADO", "ARQUIVADO"},
}
BOOLEAN_FIELDS = {"compatible_children", "compatible_animals", "vaccinated", "neutered", "dewormed", "special_needs"}
HOME_TYPES = {"APARTAMENTO", "CASA", "SITIO"}
EDITABLE = set(TEXT_LIMITS) | set(ENUMS) | BOOLEAN_FIELDS | {"age_months", "weight_kg", "uf", "suitable_home_types"}
COMMON_EDITABLE = EDITABLE - {"status"}


class PetInputError(ValueError):
    pass


def validate_pet(payload):
    """Full editable representation, with fixed field-only errors."""
    if not isinstance(payload, dict) or set(payload) != EDITABLE:
        raise PetInputError("Campos de pet inválidos.")
    result = dict(payload)
    for key, limit in TEXT_LIMITS.items():
        value = result[key]
        if not isinstance(value, str) or len(value.strip()) > limit:
            raise PetInputError("Confira o campo " + key + ".")
        result[key] = value.strip()
    if any(not result[key] for key in ("name", "description", "city")):
        raise PetInputError("Preencha os dados obrigatórios.")
    for key, allowed in ENUMS.items():
        if not isinstance(result[key], str) or result[key] not in allowed:
            raise PetInputError("Confira o campo " + key + ".")
    if not isinstance(result["uf"], str) or result["uf"].upper() not in UFS - {""}:
        raise PetInputError("Confira a UF.")
    result["uf"] = result["uf"].upper()
    for key in BOOLEAN_FIELDS:
        if result[key] is not None and type(result[key]) is not bool:
            raise PetInputError("Confira o campo " + key + ".")
    age, weight = result["age_months"], result["weight_kg"]
    if age is not None and (type(age) is not int or not 0 <= age <= 1200):
        raise PetInputError("Confira a idade.")
    if weight is not None and (type(weight) not in (int, float) or not 0 < weight <= 1000):
        raise PetInputError("Confira o peso.")
    homes = result["suitable_home_types"]
    if (not isinstance(homes, list) or len(homes) > 3 or
            not all(isinstance(v, str) and v in HOME_TYPES for v in homes) or len(set(homes)) != len(homes)):
        raise PetInputError("Confira as residências compatíveis.")
    return result


def validate_pet_details(payload):
    """Validate descriptive fields; availability and ownership stay server-owned."""
    if not isinstance(payload, dict) or set(payload) != COMMON_EDITABLE:
        raise PetInputError("Campos de pet invalidos.")
    validated = validate_pet({**payload, "status": "PAUSADO"})
    validated.pop("status")
    return validated
