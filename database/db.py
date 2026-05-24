import aiosqlite
import logging
from config import config

logger = logging.getLogger(__name__)

async def init_db():
    """Initializes the database and creates tables if they don't exist."""
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT,
                url TEXT,
                status TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS fb_pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id TEXT UNIQUE,
                access_token TEXT,
                page_name TEXT
            )
        ''')
        await db.commit()
        logger.info("Database initialized successfully.")

async def get_setting(key: str, default=None):
    async with aiosqlite.connect(config.DB_PATH) as db:
        async with db.execute('SELECT value FROM settings WHERE key = ?', (key,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else default

async def set_setting(key: str, value: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute('''
            INSERT INTO settings (key, value) 
            VALUES (?, ?) 
            ON CONFLICT(key) DO UPDATE SET value=excluded.value
        ''', (key, value))
        await db.commit()

async def add_log(user_id: int, action: str, url: str = None, status: str = "started"):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute('''
            INSERT INTO logs (user_id, action, url, status) 
            VALUES (?, ?, ?, ?)
        ''', (user_id, action, url, status))
        await db.commit()

async def get_stats():
    async with aiosqlite.connect(config.DB_PATH) as db:
        async with db.execute('SELECT COUNT(*) FROM logs WHERE action="download"') as cursor:
            total_downloads = (await cursor.fetchone())[0]
        async with db.execute('SELECT COUNT(*) FROM logs WHERE action="upload" AND status="success"') as cursor:
            successful_uploads = (await cursor.fetchone())[0]
        return {"total_downloads": total_downloads, "successful_uploads": successful_uploads}

# --- FB Pages Methods ---
async def add_fb_page(page_id: str, access_token: str, page_name: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute('''
            INSERT INTO fb_pages (page_id, access_token, page_name) 
            VALUES (?, ?, ?) 
            ON CONFLICT(page_id) DO UPDATE SET access_token=excluded.access_token, page_name=excluded.page_name
        ''', (page_id, access_token, page_name))
        await db.commit()

async def get_fb_pages():
    async with aiosqlite.connect(config.DB_PATH) as db:
        async with db.execute('SELECT page_id, access_token, page_name FROM fb_pages') as cursor:
            rows = await cursor.fetchall()
            return [{"page_id": r[0], "access_token": r[1], "page_name": r[2]} for r in rows]

async def get_fb_page(page_id: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        async with db.execute('SELECT page_id, access_token, page_name FROM fb_pages WHERE page_id = ?', (page_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return {"page_id": row[0], "access_token": row[1], "page_name": row[2]}
            return None

async def remove_fb_page(page_id: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute('DELETE FROM fb_pages WHERE page_id = ?', (page_id,))
        await db.commit()
