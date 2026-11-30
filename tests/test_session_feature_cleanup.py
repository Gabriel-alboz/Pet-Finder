import time
import unittest
from unittest.mock import AsyncMock, patch
import reflex as rx
from Pet_Finder.auth import LoginState
from Pet_Finder.home import HomeState
from Pet_Finder.communication import CommunicationState, Message
from Pet_Finder.quiz import QuizState
from Pet_Finder.services.xano import AuthenticatedSession, AuthenticatedUser


class FeatureCleanupTests(unittest.IsolatedAsyncioTestCase):
    async def tree(self):
        root = rx.State(_reflex_internal_init=True)
        auth = await root.get_state(LoginState)
        auth._auth_token, auth._user_id, auth._account_type = "old-synthetic-token", 1, "ADOTANTE"
        auth._expires_at, auth._home_verified = time.time() + 60, True
        auth.account_fields = {"name": "Old fixture"}
        chat = await root.get_state(CommunicationState)
        chat._token, chat._owner, chat.draft = auth._auth_token, 1, "Old private draft"
        chat.messages = [Message(1, "Old private message", True, "Fixture time")]
        quiz = await root.get_state(QuizState)
        quiz._owner_id, quiz.answers = 1, {"city": "Old fixture"}
        home = await root.get_state(HomeState)
        home.active_section = "chats"
        return root, auth, chat, quiz, home

    async def test_logout_clears_server_tree_before_returning_redirect(self):
        root, auth, chat, quiz, home = await self.tree()
        with patch("httpx.AsyncClient", side_effect=AssertionError("No HTTP")):
            redirect = await auth.logout_and_clear()
        self.assertEqual(auth._auth_token, "")
        self.assertEqual(auth.account_fields, {})
        self.assertEqual((chat._token, chat.draft, chat.messages), ("", "", []))
        self.assertEqual(quiz.answers, {})
        self.assertEqual(home.active_section, "home")
        self.assertIn("/login", str(redirect))

    async def test_new_login_never_establishes_session_over_old_feature_data(self):
        root, auth, chat, quiz, home = await self.tree()
        async def authenticate(*args):
            self.assertEqual((chat.messages, chat.draft, quiz.answers), ([], "", {}))
            self.assertEqual(auth._auth_token, "")
            return AuthenticatedSession("new-synthetic-token", time.time() + 60, AuthenticatedUser(20, "New fixture", "ONG"))
        with patch("Pet_Finder.auth.authenticate", authenticate):
            events = [event async for event in auth.handle_submit({"email": "fixture@example.test", "password": "synthetic"})]
        self.assertEqual(auth._user_id, 20)
        self.assertIn("/home", str(events))

    async def test_cleanup_failure_prevents_new_authentication(self):
        root, auth, chat, quiz, home = await self.tree()
        with patch.object(LoginState, "get_state", AsyncMock(side_effect=RuntimeError("PRIVATE_MARKER"))), patch("Pet_Finder.auth.authenticate", AsyncMock()) as login:
            _ = [event async for event in auth.handle_submit({"email": "fixture@example.test", "password": "synthetic"})]
            login.assert_not_awaited()
        self.assertFalse(auth.can_view_home)
        self.assertEqual(auth._auth_token, "")
        self.assertNotIn("PRIVATE_MARKER", auth.error_message)
