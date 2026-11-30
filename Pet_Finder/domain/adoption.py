"""Authorization/transition policy. Atomic persistence must also enforce it in Xano."""

ACTIVE_STATUSES = frozenset({"PENDENTE", "EM_ANALISE", "APROVADA"})
ONG_TRANSITIONS = {
    "PENDENTE": {"EM_ANALISE", "RECUSADA"},
    "EM_ANALISE": {"APROVADA", "RECUSADA"},
    "APROVADA": {"CONCLUIDA", "RECUSADA"},
}


class AdoptionPolicyError(ValueError):
    """Safe fixed message; never interpolate account or request data."""


def authorize_transition(*, actor_id, account_type, adopter_id, ngo_id,
                         current, target, pet_available):
    ids = (actor_id, adopter_id, ngo_id)
    if not all(type(i) is int and i > 0 for i in ids):
        raise AdoptionPolicyError("Operação não autorizada.")
    if account_type == "ADOTANTE" and actor_id == adopter_id:
        allowed = current in ACTIVE_STATUSES and target == "CANCELADA"
    elif account_type == "ONG" and actor_id == ngo_id:
        allowed = target in ONG_TRANSITIONS.get(current, set())
    else:
        allowed = False
    if not allowed:
        raise AdoptionPolicyError("Transição não autorizada.")
    if target in {"APROVADA", "CONCLUIDA"} and pet_available is not True:
        raise AdoptionPolicyError("Animal indisponível.")
    return target


def authorize_new_request(*, account_type, actor_id, pet_owner_id,
                          pet_available, has_active_request):
    if (account_type != "ADOTANTE" or type(actor_id) is not int or actor_id <= 0
            or type(pet_owner_id) is not int or pet_owner_id <= 0 or actor_id == pet_owner_id):
        raise AdoptionPolicyError("Solicitação não autorizada.")
    if pet_available is not True or has_active_request is not False:
        raise AdoptionPolicyError("Solicitação indisponível.")
    return True
