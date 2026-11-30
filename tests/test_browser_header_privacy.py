"""Real Reflex serialization paths, synthetic headers only, no server/network."""
import copy
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import reflex as rx
from reflex.app import _sio_dumps
from reflex.event import Event
from reflex.istate.data import RouterData
from reflex.state import StateUpdate, _resolve_delta
from socketio.packet import Packet
from Pet_Finder.Pet_Finder import browser_request_headers, browser_chained_event
from Pet_Finder.auth import LoginState


MARKERS = ("SYNTHETIC_COOKIE_ONLY", "SYNTHETIC_AUTH_ONLY", "SYNTHETIC_CUSTOM_ONLY")


def routing():
    return {"headers": {"cookie": MARKERS[0], "aUtHoRiZaTiOn": MARKERS[1],
                        "X-Unlisted-Secret": MARKERS[2], "origin": "https://synthetic.example.test"},
            "pathname": "/home", "asPath": "/home?tab=pets", "query": {"tab": "pets"}}


class BrowserHeaderPrivacyTests(unittest.IsolatedAsyncioTestCase):
    def assert_private(self, encoded):
        for marker in MARKERS:
            self.assertNotIn(marker, encoded)

    def root(self):
        state = rx.State(_reflex_internal_init=True)
        state.router_data = state._update_router_vars(routing(), {})
        return state

    async def test_hydration_update_omits_header_values_but_retains_server_context(self):
        root = self.root()
        original = copy.deepcopy(root.router_data)
        delta = await _resolve_delta(root.dict())
        with patch("httpx.AsyncClient", side_effect=AssertionError("No HTTP")):
            wire = _sio_dumps(StateUpdate(delta=delta))
        self.assert_private(wire)
        self.assertEqual(root.router_data, original)
        self.assertEqual(root.router.headers.cookie, MARKERS[0])
        self.assertEqual(root.router.headers.raw_headers["aUtHoRiZaTiOn"], MARKERS[1])

    async def test_incremental_delta_and_reconnect_reapply_privacy(self):
        root = self.root()
        for marker in (MARKERS[0], "SYNTHETIC_RECONNECT_COOKIE"):
            data = routing()
            data["headers"]["cookie"] = marker
            root.router_data = root._update_router_vars(data, root.router_data)
            wire = _sio_dumps(StateUpdate(delta=await _resolve_delta(root.get_delta())))
            self.assert_private(wire)
            self.assertNotIn(marker, wire)
            self.assertEqual(root.router.headers.cookie, marker)

    async def test_chained_on_load_events_keep_navigation_and_never_return_headers(self):
        source = routing()
        original = copy.deepcopy(source)
        events = Event.from_event_type(LoginState.require_auth, router_data=source)
        wire = _sio_dumps(StateUpdate(events=events))
        self.assert_private(wire)
        body = json.loads(wire)
        route = body["events"][0]["router_data"]
        self.assertEqual(route, {key: source[key] for key in ("pathname", "asPath", "query")})
        self.assertEqual(source, original)
        self.assertEqual(events[0].router_data["headers"]["cookie"], MARKERS[0])

    async def test_encoded_socketio_packet_contains_no_header_credentials(self):
        root = self.root()
        update = StateUpdate(delta=await _resolve_delta(root.dict()),
                             events=[Event(name="synthetic.navigation", router_data=routing(), payload={"safe": True})])
        packet = Packet(data=["event", update])
        # This is the same JSON formatter configured by reflex.app for Socket.IO.
        packet.json = SimpleNamespace(dumps=_sio_dumps, loads=json.loads)
        encoded = packet.encode()
        self.assert_private(encoded)
        self.assertIn("synthetic.navigation", encoded)
        self.assertEqual(json.loads(encoded[1:])[1]["events"][0]["payload"], {"safe": True})

    async def test_nested_router_and_component_literal_are_filtered(self):
        router = RouterData.from_router_data(routing())
        encoded = _sio_dumps({"nested": router})
        literal = str(rx.Var.create(router.headers))
        self.assert_private(encoded)
        self.assert_private(literal)
        self.assertIn("/home", encoded)
        self.assertEqual(router.headers.cookie, MARKERS[0])

    async def test_header_shape_and_event_payload_are_preserved(self):
        router = RouterData.from_router_data(routing())
        headers = browser_request_headers(router.headers)
        self.assertIn("cookie", headers)
        self.assertEqual(headers["raw_headers"], {})
        self.assertTrue(all(value == "" for key, value in headers.items() if key != "raw_headers"))
        event = Event(name="synthetic.action", router_data=routing(), payload={"page": 2})
        self.assertEqual(browser_chained_event(event)["payload"], {"page": 2})
        self.assertEqual(event.payload, {"page": 2})

    async def test_backend_token_stays_private_alongside_router_filter(self):
        root = self.root()
        auth = await root.get_state(LoginState)
        auth._auth_token = "SYNTHETIC_XANO_BACKEND_ONLY"
        wire = _sio_dumps(StateUpdate(delta=await _resolve_delta(root.dict())))
        self.assert_private(wire)
        self.assertNotIn("SYNTHETIC_XANO_BACKEND_ONLY", wire)
        self.assertEqual(auth._auth_token, "SYNTHETIC_XANO_BACKEND_ONLY")
