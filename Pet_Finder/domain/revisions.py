"""Candidate optimistic aggregate commands, to be persisted by a unique INSERT.

No database or HTTP here. The deployment must enforce UNIQUE(pet_id, revision)
and derive the current aggregate from the latest accepted revision. A Python
lock, a last-write-wins cache or an ordinary transaction is not a substitute.
"""
from copy import deepcopy
from uuid import UUID
import time
from Pet_Finder.domain.pets import validate_pet, EDITABLE
from Pet_Finder.domain.adoption import ACTIVE_STATUSES, authorize_new_request, authorize_transition
from Pet_Finder.domain.communication import authorize_conversation

MAX_NORMAL_REVISION = 200


class RevisionConflict(ValueError):
    pass


class AggregateError(ValueError):
    pass


def initial_state(pet_id, owner_id, fields):
    if not all(type(v) is int and v > 0 for v in (pet_id, owner_id)):
        raise AggregateError("Identidade inválida.")
    return {"pet_id": pet_id, "owner_id": owner_id, "revision": 0,
            "fields": validate_pet(fields), "requests": {}}


def apply_command(current, *, actor_id, account_type, expected_revision, action, payload):
    if type(expected_revision) is not int or expected_revision != current["revision"]:
        raise RevisionConflict("O animal foi alterado. Consulte novamente.")
    if type(actor_id) is not int or actor_id <= 0 or account_type not in {"ADOTANTE", "ONG"}:
        raise AggregateError("Operação não autorizada.")
    state = deepcopy(current)
    fields, requests = state["fields"], state["requests"]
    occurred_at = int(time.time() * 1000)
    at_capacity = current["revision"] >= MAX_NORMAL_REVISION
    if action == "EDIT_PET":
        if account_type != "ONG" or actor_id != current["owner_id"]:
            raise AggregateError("Operação não autorizada.")
        if fields["status"] == "ADOTADO":
            raise AggregateError("Animal com adoção concluída.")
        if at_capacity and (not isinstance(payload, dict) or payload.get("status") != "ARQUIVADO" or fields["status"] == "ARQUIVADO"):
            raise AggregateError("Limite de novas alterações atingido; solicitações existentes continuam disponíveis.")
        state["fields"] = validate_pet(payload)
    elif action == "CREATE_REQUEST":
        if at_capacity:
            raise AggregateError("Limite de novas alterações atingido; solicitações existentes continuam disponíveis.")
        if not isinstance(payload, dict) or set(payload) != {"request_id", "message"}:
            raise AggregateError("Solicitação inválida.")
        key, message = payload["request_id"], payload["message"]
        try:
            if not isinstance(key, str) or str(UUID(key)) != key:
                raise ValueError()
        except (ValueError, AttributeError):
            raise AggregateError("Solicitação inválida.") from None
        if not isinstance(message, str) or not message.strip() or len(message) > 1000:
            raise AggregateError("Apresentação inválida.")
        if key in requests or len(requests) >= 100:
            raise AggregateError("Solicitação indisponível.")
        active = any(r["adopter_id"] == actor_id and r["status"] in ACTIVE_STATUSES for r in requests.values())
        authorize_new_request(account_type=account_type, actor_id=actor_id,
                              pet_owner_id=current["owner_id"], pet_available=fields["status"] == "DISPONIVEL",
                              has_active_request=active)
        requests[key] = {"adopter_id": actor_id, "status": "PENDENTE", "message": message.strip(),
                         "history": [{"status": "PENDENTE", "changed_at": occurred_at, "actor_type": "ADOTANTE"}]}
    elif action == "START_CONVERSATION":
        if at_capacity:
            raise AggregateError("Limite de novas alterações atingido; solicitações existentes continuam disponíveis.")
        if not isinstance(payload, dict) or set(payload) != {"request_id"} or not isinstance(payload["request_id"], str) or payload["request_id"] not in requests:
            raise AggregateError("Solicitação indisponível.")
        request = requests[payload["request_id"]]
        authorize_conversation(actor_id=actor_id, adopter_id=request["adopter_id"], ngo_id=state["owner_id"], request_status=request["status"])
    elif action == "TRANSITION_REQUEST":
        if not isinstance(payload, dict) or set(payload) != {"request_id", "target"}:
            raise AggregateError("Solicitação inválida.")
        key, target = payload["request_id"], payload["target"]
        if not isinstance(key, str) or key not in requests:
            raise AggregateError("Solicitação indisponível.")
        request = requests[key]
        authorize_transition(actor_id=actor_id, account_type=account_type, adopter_id=request["adopter_id"],
                             ngo_id=state["owner_id"], current=request["status"], target=target,
                             pet_available=fields["status"] == "DISPONIVEL")
        request["status"] = target
        request["history"].append({"status": target, "changed_at": occurred_at, "actor_type": account_type})
        if target == "CONCLUIDA":
            fields["status"] = "ADOTADO"
            for other_key, other in requests.items():
                if other_key != key and other["status"] in ACTIVE_STATUSES:
                    other["status"] = "RECUSADA"
                    other["history"].append({"status": "RECUSADA", "changed_at": occurred_at, "actor_type": "ONG"})
    else:
        raise AggregateError("Operação inválida.")
    state["revision"] += 1
    return state


def public_pet(state):
    """Never expose request messages, applicants or internal event payloads."""
    return {"id": state["pet_id"], "owner_id": state["owner_id"],
            "revision": state["revision"],
            **{key: deepcopy(state["fields"][key]) for key in EDITABLE}}


def own_requests(state, actor_id, account_type):
    if type(actor_id) is not int or actor_id <= 0 or account_type not in {"ONG", "ADOTANTE"}:
        raise AggregateError("Operação não autorizada.")
    if account_type == "ONG" and actor_id != state["owner_id"]:
        raise AggregateError("Operação não autorizada.")
    return [{"id": key, "pet_id": state["pet_id"], **deepcopy(request)}
            for key, request in state["requests"].items()
            if (account_type == "ONG" and actor_id == state["owner_id"]) or
               (account_type == "ADOTANTE" and actor_id == request["adopter_id"])]
