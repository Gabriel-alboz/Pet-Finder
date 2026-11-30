import copy
import os
import time
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4
from Pet_Finder.auth import LoginState
from Pet_Finder.adoptions import AdoptionState, RequestCard
from Pet_Finder.communication import CommunicationState
from Pet_Finder.services import adoptions, communication
from Pet_Finder.services.xano import XanoServiceUnavailable


def auth():
    value = LoginState(_reflex_internal_init=True)
    value._auth_token, value._user_id, value._account_type = "synthetic-private", 1, "ADOTANTE"
    value._expires_at, value._home_verified = time.time() + 60, True
    return value


class DomainClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_adoption_input_and_versioned_ack(self):
        key = str(uuid4())
        with patch.object(adoptions, "request_domain", AsyncMock(return_value={"id": key, "pet_id": 2, "revision": 5})) as call:
            await adoptions.create_request("synthetic", 2, 4, "Fixture")
            self.assertEqual(call.call_args.kwargs["payload"], {"expected_revision": 4, "message": "Fixture"})
            self.assertNotIn("adopter_id", call.call_args.kwargs["payload"])
        with patch.object(adoptions, "request_domain", AsyncMock(return_value={"id": key, "pet_id": 2, "revision": 4})):
            with self.assertRaises(XanoServiceUnavailable):
                await adoptions.transition_request("synthetic", key, 2, 4, "CANCELADA")

    async def test_adoption_invalid_inputs_make_no_http(self):
        with patch.object(adoptions, "request_domain", AsyncMock()) as call:
            for value in ("", "x" * 1001, "x\x00y"):
                with self.assertRaises(ValueError):
                    await adoptions.create_request("synthetic", 2, 0, value)
            with self.assertRaises(ValueError):
                await adoptions.transition_request("synthetic", "../other", 2, 0, "CONCLUIDA")
            call.assert_not_called()

    async def test_message_sender_is_not_payload_input(self):
        key = str(uuid4())
        with patch.object(communication, "_call", AsyncMock(return_value={"id": 7})) as call:
            self.assertEqual(await communication.send_message("synthetic", 2, "<script>fixture</script>", key), 7)
            self.assertEqual(set(call.call_args.kwargs["payload"]), {"content", "client_id"})
            self.assertEqual(call.call_args.kwargs["payload"]["client_id"], key)

    async def test_history_rejects_duplicate_ids_extra_fields_and_out_of_order(self):
        message = dict(id=3, sender_id=2, content="Fixture", created_at=1)
        for messages in ([message, message], [{**message, "email": "forged"}], [{**message, "id": 1}]):
            with patch.object(communication, "_call", AsyncMock(return_value={"items": messages})):
                with self.assertRaises(XanoServiceUnavailable):
                    await communication.messages("synthetic", 1, 2)

    async def test_notifications_reject_arbitrary_kind_or_paths(self):
        notice = dict(id=1, kind="EXECUTE_SCRIPT", conversation_id=2, request_id=None, created_at=0)
        data = dict(items=[notice], curPage=1, nextPage=None, itemsTotal=1)
        with patch.object(communication, "_call", AsyncMock(return_value=data)):
            with self.assertRaises(XanoServiceUnavailable):
                await communication.notifications("synthetic")

    async def test_unconfigured_transport_fails_closed(self):
        from Pet_Finder.services.domain_api import request_domain
        with patch.dict(os.environ, XANO_COMMUNICATION_API_BASE_URL=""), patch("httpx.AsyncClient") as client:
            with self.assertRaises(XanoServiceUnavailable):
                await request_domain("XANO_COMMUNICATION_API_BASE_URL", "synthetic", "GET", "conversations")
            client.assert_not_called()


class DomainStateTests(unittest.IsolatedAsyncioTestCase):
    async def test_adoption_disabled_causes_no_write(self):
        state, user = AdoptionState(_reflex_internal_init=True), auth()
        with patch.object(AdoptionState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_ADOPTIONS_ENABLED="0"), patch("Pet_Finder.adoptions.create_request", AsyncMock()) as call:
            _ = [event async for event in state.submit_request({"pet_id": "2", "revision": "0", "message": "Fixture"})]
            call.assert_not_awaited()

    async def test_ambiguous_transition_invalidates_old_versions(self):
        state, user = AdoptionState(_reflex_internal_init=True), auth()
        key = str(uuid4())
        state.items = [RequestCard(key, 2, "Fixture", "PENDENTE", "Fixture", 0)]
        state.selected_request, state.selected_target = key, "CANCELADA"
        with patch.object(AdoptionState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_ADOPTIONS_ENABLED="1"), patch("Pet_Finder.adoptions.transition_request", AsyncMock(side_effect=TimeoutError("PRIVATE_BODY"))):
            _ = [event async for event in state.confirm_transition()]
        self.assertEqual(state.items, [])
        self.assertNotIn("PRIVATE_BODY", state.error)

    async def test_message_error_preserves_draft_and_idempotency_key(self):
        state, user = CommunicationState(_reflex_internal_init=True), auth()
        state._owner, state._token, state.conversation_id = 1, user._auth_token, 2
        state.draft = "Fixture draft"
        with patch.object(CommunicationState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_COMMUNICATION_ENABLED="1"), patch.object(communication, "send_message", AsyncMock(side_effect=TimeoutError("PRIVATE_BODY"))) as send:
            _ = [event async for event in state.send()]
            first = send.call_args.args[-1]
            _ = [event async for event in state.send()]
            self.assertEqual(send.call_args.args[-1], first)
        self.assertEqual(state.draft, "Fixture draft")
        self.assertNotIn("PRIVATE_BODY", state.error)

    async def test_previous_session_response_not_rendered(self):
        state, user = CommunicationState(_reflex_internal_init=True), auth()
        async def changed(*args):
            user._auth_token = "new-synthetic"
            return dict(items=[dict(id=1, pet_name="Old fixture", created_at=0)], curPage=1, nextPage=None, itemsTotal=1)
        with patch.object(CommunicationState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_COMMUNICATION_ENABLED="1"), patch.object(communication, "conversations", changed):
            _ = [event async for event in state.load_conversations()]
        self.assertEqual(state.conversations, [])

    async def test_disabled_chat_makes_no_http(self):
        state, user = CommunicationState(_reflex_internal_init=True), auth()
        with patch.object(CommunicationState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_COMMUNICATION_ENABLED="0"), patch.object(communication, "conversations", AsyncMock()) as call:
            _ = [event async for event in state.load_conversations()]
            call.assert_not_awaited()
