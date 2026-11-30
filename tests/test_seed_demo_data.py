import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from scripts import seed_demo_data


class DemoInventoryTests(unittest.IsolatedAsyncioTestCase):
    async def inventory(self, handler):
        client = httpx.AsyncClient(
            base_url=seed_demo_data.PET_BASE, transport=httpx.MockTransport(handler)
        )
        session = SimpleNamespace(token="test", user=SimpleNamespace(user_id=12))
        with patch.object(seed_demo_data.httpx, "AsyncClient", return_value=client):
            return await seed_demo_data.list_own(session)

    async def test_checks_all_pages(self):
        def respond(request):
            page = int(request.url.params["page"])
            return httpx.Response(200, json={"data": {
                "curPage": page, "nextPage": 2 if page == 1 else None, "itemsTotal": 2,
                "items": [{"id": page, "name": f"Pet {page}", "owner_id": 12}],
            }})

        self.assertEqual([pet["id"] for pet in await self.inventory(respond)], [1, 2])

    async def test_rate_limit_is_not_an_empty_inventory(self):
        with self.assertRaisesRegex(RuntimeError, "DEMO_STOP_LIMIT"):
            await self.inventory(lambda request: httpx.Response(429))

    async def test_incomplete_or_foreign_inventory_is_rejected(self):
        for items, message in [
            ([], "owned_inventory_incomplete"),
            ([{"id": 1, "name": "Pet", "owner_id": 13}], "owned_inventory_invalid"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(RuntimeError, message):
                await self.inventory(lambda request: httpx.Response(200, json={"data": {
                    "curPage": 1, "nextPage": None, "itemsTotal": 1, "items": items,
                }}))
