import asyncio
import httpx

BASE = "https://x8ki-letl-twmt.n7.xano.io/api:A7eXLPWX:v1/"

async def main():
    async with httpx.AsyncClient(follow_redirects=False, timeout=15) as client:
        for method, path in (
            ("GET", "ngo/public-profile"),
            ("PUT", "ngo/public-profile"),
            ("GET", "organizations"),
            ("GET", "organizations/1"),
            ("GET", "organizations/1/pets"),
        ):
            response = await client.request(
                method,
                BASE + path,
                headers={"Authorization": "Bearer synthetic-invalid"},
                json={} if method == "PUT" else None,
            )
            print(method, path, response.status_code)

asyncio.run(main())
