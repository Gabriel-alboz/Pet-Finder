"""Pure local checks. Findings contain categories and fixed paths, never values."""

import re

CATEGORIES = ("ESTRUTURA_JSON", "ALLOWLIST", "MASCARAS", "PADROES_DOCUMENTAIS", "TELEFONE")
DATA_KEYS = set("id name email account_type phone address city uf adopter_profile ngo_profile".split())
PREFERENCES = set("species sizes age_ranges preferred_sex preferred_city preferred_uf description".split())
SHAPES = {
    "$": {"data"},
    "$.data": DATA_KEYS,
    "$.data.ngo_profile": {"cnpj_masked", "description"},
    "$.data.adopter_profile": {"cpf_masked", "about_me", "adoption_preferences", "consents"},
    "$.data.adopter_profile.adoption_preferences": PREFERENCES,
    "$.data.adopter_profile.consents": {"discoverable_by_ngos", "allow_ngo_contact"},
}
DOCUMENT = re.compile(
    r"(?<![0-9])(?:[0-9]{14}|[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|"
    r"[0-9]{2}\.[0-9]{3}\.[0-9]{3}/[0-9]{4}-[0-9]{2})(?![0-9])"
)
MASKS = {
    "$.data.adopter_profile.cpf_masked": re.compile(r"\*\*\*\.\*\*\*\.\*\*\*-[0-9]{2}"),
    "$.data.ngo_profile.cnpj_masked": re.compile(r"\*\*\.\*\*\*\.\*\*\*/\*\*\*\*-[0-9]{2}"),
}
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()) | {""}


def identity(value):
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        value = int(value)
    return value if type(value) is int and value > 0 else None


def phone_valid(value):
    # Empty is the documented read default. Nonempty matches signup normalization.
    return isinstance(value, str) and (value == "" or re.fullmatch(r"[0-9]{10,11}", value) is not None)


def validate_profile(body, kind):
    """Return sanitized (category, path) pairs; no network, logging or persistence."""
    findings = set()

    def fail(category, path):
        findings.add((category, path))

    def walk(value, path, known=True):
        if isinstance(value, dict):
            expected = SHAPES.get(path) if known else None
            if expected is not None and expected - value.keys():
                fail("ALLOWLIST", path)
            for key, child in value.items():
                permitted = expected is not None and key in expected
                target = path + "." + key if permitted else path + ".<campo_nao_permitido>"
                if not permitted:
                    fail("ALLOWLIST", target)
                walk(child, target, permitted)
        elif isinstance(value, list):
            for child in value:
                walk(child, path + "[]", known)
        elif isinstance(value, str):
            # Exception is only this full path AND a validated phone representation.
            if path == "$.data.phone" and phone_valid(value):
                return
            if DOCUMENT.search(value):
                fail("PADROES_DOCUMENTAIS", path)

    walk(body, "$")
    if not isinstance(body, dict) or not isinstance(body.get("data"), dict):
        fail("ESTRUTURA_JSON", "$.data")
        return sorted(findings)
    data = body["data"]
    if kind not in ("ADOTANTE", "ONG") or data.get("account_type") != kind or identity(data.get("id")) is None:
        fail("ESTRUTURA_JSON", "$.data")
    for key in ("name", "phone", "address", "city", "uf"):
        if not isinstance(data.get(key), str):
            fail("ESTRUTURA_JSON", "$.data." + key)
    if data.get("email") is not None and not isinstance(data["email"], str):
        fail("ESTRUTURA_JSON", "$.data.email")
    if not phone_valid(data.get("phone")):
        fail("TELEFONE", "$.data.phone")

    active = "adopter_profile" if kind == "ADOTANTE" else "ngo_profile"
    opposite = "ngo_profile" if kind == "ADOTANTE" else "adopter_profile"
    if data.get(opposite) is not None:
        fail("ESTRUTURA_JSON", "$.data." + opposite)
    profile = data.get(active)
    path = "$.data." + active
    if not isinstance(profile, dict):
        fail("ESTRUTURA_JSON", path)
        return sorted(findings)

    mask_key = "cpf_masked" if kind == "ADOTANTE" else "cnpj_masked"
    mask = profile.get(mask_key)
    if mask is not None and (not isinstance(mask, str) or MASKS[path + "." + mask_key].fullmatch(mask) is None):
        fail("MASCARAS", path + "." + mask_key)

    def bounded(obj, key, limit, parent):
        value = obj.get(key)
        if not isinstance(value, str) or len(value) > limit:
            fail("ESTRUTURA_JSON", parent + "." + key)

    if kind == "ONG":
        bounded(profile, "description", 2000, path)
    else:
        bounded(profile, "about_me", 1000, path)
        pref = profile.get("adoption_preferences")
        cons = profile.get("consents")
        pp = path + ".adoption_preferences"
        cp = path + ".consents"
        if not isinstance(pref, dict):
            fail("ESTRUTURA_JSON", pp)
        else:
            for key in ("species", "sizes", "age_ranges"):
                items = pref.get(key)
                if (not isinstance(items, list) or len(items) > 20 or
                    not all(isinstance(v, str) and 0 < len(v) <= 50 and v.strip() == v for v in items)):
                    fail("ESTRUTURA_JSON", pp + "." + key)
                elif len(set(items)) != len(items):
                    fail("ESTRUTURA_JSON", pp + "." + key)
            sex = pref.get("preferred_sex")
            if sex is not None and (not isinstance(sex, str) or len(sex) > 50):
                fail("ESTRUTURA_JSON", pp + ".preferred_sex")
            bounded(pref, "preferred_city", 120, pp)
            bounded(pref, "description", 1000, pp)
            uf = pref.get("preferred_uf")
            if not isinstance(uf, str) or uf not in UFS:
                fail("ESTRUTURA_JSON", pp + ".preferred_uf")
        if not isinstance(cons, dict):
            fail("ESTRUTURA_JSON", cp)
        else:
            for key in SHAPES[cp]:
                if type(cons.get(key)) is not bool:
                    fail("ESTRUTURA_JSON", cp + "." + key)
    return sorted(findings)
