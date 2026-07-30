import httpx, asyncio

async def main():
    async with httpx.AsyncClient() as c:
        r = await c.post('http://localhost:8000/api/v1/auth/login', 
                         json={'identifier': 'admin', 'password': 'admin123'})
        print(f"Status: {r.status_code}")
        print(f"Body: {r.text[:300]}")

asyncio.run(main())
