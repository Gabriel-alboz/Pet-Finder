import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from Pet_Finder.domain.communication import (
    authorize_conversation, message_payload, notification_recipient, CommunicationError,
)
from Pet_Finder.quiz import QuizState, QUESTIONS
from test_pet_quiz_contracts import quiz_fixture


class CommunicationTests(unittest.TestCase):
    def test_participants_and_safe_plain_text(self):
        self.assertTrue(authorize_conversation(actor_id=1, adopter_id=1, ngo_id=2, request_status="PENDENTE"))
        self.assertEqual(message_payload(actor_id=1, participants=[1,2], content=" <b>texto</b> "),
                         {"sender_id": 1, "content": "<b>texto</b>"})

    def test_third_party_empty_oversized_and_spoofed_senders(self):
        for actor, content in ((3,"texto"), (True,"texto"), (1,""), (1,"x"*2001), (1,"x\x00")):
            with self.assertRaises(CommunicationError):
                message_payload(actor_id=actor, participants=[1,2], content=content)
        with self.assertRaises(CommunicationError):
            authorize_conversation(actor_id=1, adopter_id=1, ngo_id=2, request_status="CANCELADA")

    def test_notification_recipient_derived_from_event_parties(self):
        self.assertEqual(notification_recipient(event="NOVA_SOLICITACAO", actor_id=1, adopter_id=1, ngo_id=2), 2)
        self.assertEqual(notification_recipient(event="CONCLUIDA", actor_id=2, adopter_id=1, ngo_id=2), 1)
        for actor in (1, 2):
            self.assertEqual(notification_recipient(event="NOVA_MENSAGEM", actor_id=actor, adopter_id=1, ngo_id=2), 3-actor)
        with self.assertRaises(CommunicationError):
            notification_recipient(event="CONCLUIDA", actor_id=1, adopter_id=1, ngo_id=2)


class QuizStateTests(unittest.IsolatedAsyncioTestCase):
    async def test_read_only_flag_loads_but_never_saves(self):
        a = quiz_fixture()
        with self.authority(), patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="0", PETFINDER_QUIZ_READ_ENABLED="1"), patch("Pet_Finder.quiz.quiz_request", AsyncMock(return_value=a)) as call:
            _ = [event async for event in self.state.load()]
            self.assertTrue(self.state.loaded)
            _ = [event async for event in self.state.save()]
            call.assert_awaited_once_with("private-fixture")

    async def test_absent_quiz_is_not_displayed_as_saved_draft(self):
        self.state._owner_id = 1
        self.state.answers, self.state.loaded = {"city": "Synthetic unsaved draft"}, True
        with self.authority(), patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="0", PETFINDER_QUIZ_READ_ENABLED="1"), patch("Pet_Finder.quiz.quiz_request", AsyncMock(return_value=None)):
            _ = [event async for event in self.state.load()]
        self.assertFalse(self.state.loaded)
        self.assertEqual(self.state.answers, {})

    async def test_read_response_from_previous_state_generation_is_discarded(self):
        async def old_response(*args):
            self.state.clear_local()
            self.state._owner_id = 1
            return quiz_fixture()
        with self.authority(), patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="0", PETFINDER_QUIZ_READ_ENABLED="1"), patch("Pet_Finder.quiz.quiz_request", old_response):
            _ = [event async for event in self.state.load()]
        self.assertFalse(self.state.loaded)
        self.assertEqual(self.state.answers, {})

    def test_read_only_screen_has_no_save_or_edit_controls(self):
        import reflex as rx
        from Pet_Finder.quiz import quiz_view
        with patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="0", PETFINDER_QUIZ_READ_ENABLED="1"):
            rendered = str(quiz_view(lambda title, description: rx.text(title)))
        self.assertIn("Consultar respostas salvas", rendered)
        self.assertNotIn("Salvar respostas", rendered)
        self.assertNotIn("Selecione sua resposta", rendered)

    def setUp(self):
        self.state = QuizState(_reflex_internal_init=True)
        self.auth = SimpleNamespace(can_view_home=True, _account_type="ADOTANTE", _user_id=1,
                                    _auth_token="private-fixture", _clear_session=lambda: None)

    def authority(self):
        return patch.object(QuizState, "get_state", new=AsyncMock(return_value=self.auth))

    async def test_step_validation_navigation_and_account_switch(self):
        with self.authority():
            await self.state.next()
            self.assertEqual(self.state.step, 0)
            self.assertTrue(self.state.error)
            await self.state.choose("Cão")
            await self.state.next()
            self.assertEqual(self.state.step, 1)
            await self.state.previous()
            self.assertEqual(self.state.current_answer, "Cão")
            self.auth._user_id = 2
            await self.state.previous()
            self.assertEqual(self.state.answers, {})

    async def test_ngo_or_missing_session_never_saves(self):
        self.auth._account_type = "ONG"
        with self.authority(), patch("Pet_Finder.quiz.quiz_request", new=AsyncMock()) as call:
            _ = [event async for event in self.state.save()]
        call.assert_not_awaited()

    async def test_complete_answers_save_and_reload_without_live_http(self):
        a = quiz_fixture()
        labels = {key: a[key] if key == "city" else next(label for label, v in options.items() if v == a[key])
                  for key, _, options in QUESTIONS}
        self.state._owner_id = 1
        self.state.answers = labels
        with self.authority(), patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="1"), patch(
            "Pet_Finder.quiz.quiz_request", new=AsyncMock(return_value=None)) as call:
            events = [event async for event in self.state.save()]
        call.assert_awaited_once_with("private-fixture", a)
        self.assertTrue(self.state.message)
        self.assertTrue(self.state.loaded)
        self.assertGreaterEqual(len([event for event in events if event is not None]), 2)
        with self.authority(), patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="1"), patch(
            "Pet_Finder.quiz.quiz_request", new=AsyncMock(return_value=a)):
            _ = [event async for event in self.state.load()]
        self.assertEqual(self.state.answers, labels)

    async def test_quiz_save_from_previous_session_is_not_confirmed(self):
        answers = quiz_fixture()
        self.state._owner_id = 1
        self.state.answers = {key: answers[key] if key == "city" else next(label for label, value in options.items() if value == answers[key]) for key, _, options in QUESTIONS}
        async def stale(*args):
            self.state.clear_local()
        with self.authority(), patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="1"), patch("Pet_Finder.quiz.quiz_request", stale):
            _ = [event async for event in self.state.save()]
        self.assertFalse(self.state.loaded)
        self.assertEqual(self.state.message, "")

    async def test_failure_preserves_answers_without_raw_error(self):
        self.state._owner_id = 1
        a = quiz_fixture()
        self.state.answers = {key: a[key] if key == "city" else next(label for label,v in opts.items() if v == a[key])
                              for key,_,opts in QUESTIONS}
        before = dict(self.state.answers)
        with self.authority(), patch.dict(os.environ, PETFINDER_QUIZ_ENABLED="1"), patch(
            "Pet_Finder.quiz.quiz_request", new=AsyncMock(side_effect=RuntimeError("PRIVATE"))):
            _ = [event async for event in self.state.save()]
        self.assertEqual(self.state.answers, before)
        self.assertNotIn("PRIVATE", self.state.error)
