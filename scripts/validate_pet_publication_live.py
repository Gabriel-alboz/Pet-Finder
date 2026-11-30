import asyncio
import httpx

BASE = "https://x8ki-letl-twmt.n7.xano.io/api:Taw_TLZq:v1/"

async def main():
    async with httpx.AsyncClient(follow_redirects=False, timeout=15) as client:
        checks = (
            ("GET", "pets"),
            ("GET", "pets/1"),
            ("GET", "ngo/pets"),
            ("GET", "ngo/dashboard"),
            ("POST", "ngo/pets"),
            ("PATCH", "ngo/pets/1/details"),
            ("PATCH", "ngo/pets/1/availability"),
        )
        for method, path in checks:
            response = await client.request(
                method,
                BASE + path,
                headers={"Authorization": "Bearer synthetic-invalid"},
                json={} if method in ("POST", "PATCH") else None,
            )
            print(method, path, response.status_code)

asyncio.run(main())
