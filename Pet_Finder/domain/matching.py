"""Deterministic compatibility; missing evidence is explicitly reported."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MatchResult:
    score: float | None
    coverage: float
    eligible: bool
    reasons: tuple[str, ...]
    unknown: tuple[str, ...]
    blockers: tuple[str, ...]


def compatibility(preferences: dict, pet: dict) -> MatchResult:
    """Compare supplied attributes only; caller must supply authorized real data.

    Score is earned / evaluated weight. Coverage is evaluated / total weight.
    An explicit safety conflict yields no recommendation, regardless of score.
    Names are staged domain attributes, not claims about published Xano schema.
    """
    reasons, unknown, blockers = [], [], []
    earned = evaluated = 0.0
    if pet.get("status") != "DISPONIVEL":
        blockers.append("Animal indisponível para novas solicitações.")

    def add(label, weight, outcome):
        nonlocal earned, evaluated
        if outcome is None:
            unknown.append(label)
        else:
            evaluated += weight
            if outcome:
                earned += weight
                reasons.append(label)

    def choice(key, attribute):
        desired, actual = preferences.get(key), pet.get(attribute)
        if (not isinstance(desired, (list, tuple)) or not desired or
                not isinstance(actual, str) or not actual or actual == "DESCONHECIDO"):
            return None
        return actual in desired

    add("Espécie desejada", 20, choice("species", "species"))
    add("Porte desejado", 15, choice("sizes", "size"))
    add("Energia compatível com a rotina", 20, choice("energy_levels", "energy_level"))
    home, homes = preferences.get("home_type"), pet.get("suitable_home_types")
    add("Residência compatível", 15,
        home in homes if isinstance(home, str) and home and isinstance(homes, list) and homes else None)

    # Separate the 15 coexistence points so missing evidence remains visible.
    for flag, attribute, label in (
        ("has_children", "compatible_children", "Convivência com crianças"),
        ("has_other_animals", "compatible_animals", "Convivência com outros animais"),
    ):
        need, actual = preferences.get(flag), pet.get(attribute)
        outcome = None
        if type(need) is bool:
            if not need:
                # This restriction is not applicable; no invented animal attribute.
                outcome = True
            elif type(actual) is bool:
                outcome = actual
                if not actual:
                    blockers.append(label + " incompatível.")
        add(label, 7.5, outcome)
    add("Faixa etária desejada", 5, choice("age_ranges", "age_range"))

    desired_uf, actual_uf = preferences.get("preferred_uf"), pet.get("uf")
    desired_city, actual_city = preferences.get("preferred_city"), pet.get("city")
    location = None
    if isinstance(desired_uf, str) and desired_uf and isinstance(actual_uf, str) and actual_uf:
        location = desired_uf.upper() == actual_uf.upper()
        if location and isinstance(desired_city, str) and desired_city:
            location = (desired_city.strip().casefold() == actual_city.strip().casefold()
                        if isinstance(actual_city, str) and actual_city else None)
    add("Localização desejada", 10, location)
    if preferences.get("accept_special_needs") is False and pet.get("special_needs") is True:
        blockers.append("Necessidades especiais não aceitas nas preferências.")
    elif preferences.get("accept_special_needs") is False and type(pet.get("special_needs")) is not bool:
        unknown.append("Necessidades especiais não informadas")
    score = round(earned * 100 / evaluated, 2) if evaluated else None
    return MatchResult(score, round(evaluated, 2), not blockers and score is not None and score > 0,
                       tuple(reasons), tuple(unknown), tuple(blockers))


def rank_page(preferences, pets):
    """Rank only an already-authorized page; never imply a global backend rank."""
    def order(pet):
        result = compatibility(preferences, pet)
        return (bool(result.blockers), result.score is None, -(result.score or 0), -result.coverage, pet["id"])
    return sorted(pets, key=order)
