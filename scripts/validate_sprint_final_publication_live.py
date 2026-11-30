import asyncio
import httpx

CHECKS = (
    ("https://x8ki-letl-twmt.n7.xano.io/api:Xhkf5_4s:v1/", (
        ("GET", "requests"),
        ("POST", "pets/1/requests"),
        ("PATCH", "requests/00000000-0000-0000-0000-000000000001"),
        ("GET", "requests/00000000-0000-0000-0000-000000000001/history"),
    )),
    ("https://x8ki-letl-twmt.n7.xano.io/api:Kl3Pu3OX:v1/", (
        ("GET", "conversations"),
        ("POST", "conversations"),
        ("GET", "conversations/1/messages"),
        ("POST", "conversations/1/messages"),
        ("GET", "notifications"),
        ("GET", "notifications/unread"),
    )),
)

async def main():
    async with httpx.AsyncClient(follow_redirects=False, timeout=15) as client:
        for base, checks in CHECKS:
            for method, path in checks:
                response = await client.request(
                    method,
                    base + path,
                    headers={"Authorization": "Bearer synthetic-invalid"},
                    json={} if method in ("POST", "PATCH") else None,
                )
                print(method, path, response.status_code)

asyncio.run(main())
