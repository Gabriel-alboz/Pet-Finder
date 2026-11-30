import contextlib
import io
from pathlib import Path
import runpy
import os
import time
import unittest
from unittest.mock import AsyncMock, patch
import httpx
from Pet_Finder.domain.communication import next_message_sequence, CommunicationError
from Pet_Finder.auth import LoginState
from Pet_Finder.communication import CommunicationState, Conversation, Message
from Pet_Finder.services import communication
from Pet_Finder.services.xano import _auth_json, XanoCapacityError, XanoServiceUnavailable


class CapacityCursorTests(unittest.IsolatedAsyncioTestCase):
    def test_sequence_capacity_does_not_wrap_or_accept_boolean(self):
        self.assertEqual(next_message_sequence(999), 1000)
        for value in (1000, -1, True, "1"):
            with self.assertRaises(CommunicationError):
                next_message_sequence(value)

    async def test_capacity_error_never_copies_private_response_values(self):
        async with httpx.AsyncClient(base_url="https://example.test/", transport=httpx.MockTransport(lambda request: httpx.Response(400, json={"message": "Conversa atingiu o limite de mensagens.", "payload": "PRIVATE_BODY"}))) as client:
            with self.assertRaises(XanoCapacityError) as failure:
                await _auth_json(client, "POST", "conversations/1/messages", token="synthetic")
        self.assertNotIn("PRIVATE_BODY", str(failure.exception))
        self.assertEqual(failure.exception.kind, "message")

    async def test_older_cursor_rejects_inconsistent_messages(self):
        msg = dict(id=10, sender_id=1, content="Fixture", created_at=1)
        with patch.object(communication, "_call", AsyncMock(return_value={"items": [msg]})):
            with self.assertRaises(XanoServiceUnavailable):
                await communication.messages("synthetic", 1, before_id=10)
        with patch.object(communication, "_call", AsyncMock()) as call:
            with self.assertRaises(ValueError):
                await communication.messages("synthetic", 1, 10, before_id=20)
            call.assert_not_called()

    async def test_marking_partial_window_read_does_not_invent_zero_unread(self):
        state = CommunicationState(_reflex_internal_init=True)
        user = LoginState(_reflex_internal_init=True)
        user._auth_token, user._user_id, user._account_type = "synthetic", 1, "ADOTANTE"
        user._expires_at, user._home_verified = time.time() + 60, True
        state._owner, state._token, state.conversation_id = 1, user._auth_token, 2
        state.conversations = [Conversation(2, "Fixture", 7, "Other fixture")]
        state.messages = [Message(5, "Fixture", False, "Fixture time")]
        with patch.object(CommunicationState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_COMMUNICATION_ENABLED="1"), patch.object(communication, "mark_conversation_read", AsyncMock()):
            _ = [event async for event in state.mark_read(0)]
        self.assertIsNone(state.conversations[0].unread_count)

    def test_synthetic_concurrency_script_import_has_no_execution(self):
        with patch("httpx.AsyncClient", side_effect=AssertionError()), patch("getpass.getpass", side_effect=AssertionError()), patch("asyncio.run", side_effect=AssertionError()), contextlib.redirect_stdout(io.StringIO()) as output:
            runpy.run_path(str(Path("scripts/validate_pet_concurrency_manual.py")))
        self.assertEqual(output.getvalue(), "")
