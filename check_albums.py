import asyncio
import asyncpg

async def check():
    conn = await asyncpg.connect("postgresql://discordBot@localhost:5432/discordQuery")
    try:
        rows = await conn.fetch("""
            SELECT album_name, COUNT(*) as cnt 
            FROM album_tracks 
            GROUP BY album_name 
            HAVING COUNT(*) > 1
        """)
        for row in rows:
            print(f"{row['album_name']}: {row['cnt']} tracks")
    finally:
        await conn.close()

asyncio.run(check())