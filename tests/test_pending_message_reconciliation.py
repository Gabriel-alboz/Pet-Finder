"""Uncertain sends retain their identity until acknowledged. No network."""
import os
import json
import time
import unittest
from unittest.mock import AsyncMock, patch
from Pet_Finder.auth import LoginState
from Pet_Finder.communication import CommunicationState, Conversation
from Pet_Finder.services import communication as api
from Pet_Finder.services.xano import XanoCapacityError


class PendingMessageTests(unittest.IsolatedAsyncioTestCase):
    def pair(self):
        auth = LoginState(_reflex_internal_init=True)
        auth._auth_token, auth._user_id, auth._account_type = "synthetic", 1, "ADOTANTE"
        auth._home_verified, auth._expires_at = True, time.time() + 60
        state = CommunicationState(_reflex_internal_init=True)
        state._owner, state._token, state.conversation_id = 1, "synthetic", 2
        state.conversations = [Conversation(2, "Synthetic", 0, ""), Conversation(3, "Synthetic", 0, "")]
        state.draft = "Synthetic first message"
        return state, auth

    async def perform(self, state, auth, action, sender):
        with patch.object(CommunicationState, "get_state", AsyncMock(return_value=auth)), patch.dict(os.environ, PETFINDER_COMMUNICATION_ENABLED="1"), patch.object(api, "send_message", sender):
            return [event async for event in action()]

    async def test_editing_after_timeout_cannot_replace_pending_identity(self):
        state, auth = self.pair()
        sender = AsyncMock(side_effect=TimeoutError("PRIVATE_MARKER"))
        await self.perform(state, auth, state.send, sender)
        first_id, first_content = state._pending_id, state._pending_content
        state.set_draft("Synthetic second message")
        await self.perform(state, auth, state.send, sender)
        self.assertEqual(sender.await_count, 1)
        self.assertEqual((state._pending_id, state._pending_content), (first_id, first_content))
        serialized = json.dumps(state.dict(), default=str)
        self.assertNotIn(first_id, serialized)
        self.assertNotIn(first_content, serialized)
        sender = AsyncMock(return_value=4)
        await self.perform(state, auth, state.retry_pending, sender)
        self.assertEqual(sender.call_args.args, ("synthetic", 2, first_content, first_id))
        self.assertEqual(state.draft, "Synthetic second message")
        self.assertFalse(state.send_pending)
        self.assertEqual(state.messages, [])
        await self.perform(state, auth, state.send, sender)
        self.assertNotEqual(sender.call_args.args[-1], first_id)

    async def test_switch_or_reselect_does_not_lose_uncertain_send(self):
        state, auth = self.pair()
        await self.perform(state, auth, state.send, AsyncMock(side_effect=TimeoutError()))
        first_id = state._pending_id
        with patch.object(CommunicationState, "get_state", AsyncMock(return_value=auth)), patch.dict(os.environ, PETFINDER_COMMUNICATION_ENABLED="1"), patch.object(api, "messages", AsyncMock()) as read:
            for conversation_id in (2, 3):
                _ = [event async for event in state.select_conversation(conversation_id)]
            read.assert_not_awaited()
        self.assertEqual((state.conversation_id, state._pending_id), (2, first_id))
        self.assertTrue(state.send_pending)

    async def test_reconciliation_failure_keeps_key_and_sanitizes_error(self):
        state, auth = self.pair()
        sender = AsyncMock(side_effect=TimeoutError("PRIVATE_MARKER"))
        await self.perform(state, auth, state.send, sender)
        first_id = state._pending_id
        state.draft = ""
        await self.perform(state, auth, state.retry_pending, sender)
        self.assertEqual(sender.call_args.args[-1], first_id)
        self.assertNotIn("PRIVATE_MARKER", state.error)
        state.clear_local()
        self.assertFalse(state.send_pending)
        self.assertEqual((state._pending_id, state._pending_content), ("", ""))

    async def test_ack_does_not_clear_text_edited_while_request_was_pending(self):
        state, auth = self.pair()
        async def acknowledged(*args):
            state.draft = "Synthetic newer draft"
            return 4
        await self.perform(state, auth, state.send, acknowledged)
        self.assertEqual(state.draft, "Synthetic newer draft")
        self.assertFalse(state.send_pending)

    async def test_invalid_local_content_does_not_create_an_unsendable_pending_intent(self):
        state, auth = self.pair()
        state.draft = "Invalid synthetic\x00text"
        sender = AsyncMock()
        await self.perform(state, auth, state.send, sender)
        sender.assert_not_awaited()
        self.assertFalse(state.send_pending)
        self.assertEqual(state._pending_id, "")

    async def test_known_capacity_rejection_keeps_draft_without_pending_retries(self):
        state, auth = self.pair()
        await self.perform(state, auth, state.send, AsyncMock(side_effect=XanoCapacityError("message")))
        self.assertEqual(state.draft, "Synthetic first message")
        self.assertFalse(state.send_pending)
        self.assertEqual(state._pending_id, "")
