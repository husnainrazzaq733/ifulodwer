from aiohttp import web
import asyncio
from utils.logger import logger
import os

async def handle(request):
    return web.Response(text="Bot is alive and running!")

async def start_web_server():
    try:
        app = web.Application()
        app.router.add_get('/', handle)
        runner = web.AppRunner(app)
        await runner.setup()
        port = int(os.environ.get("PORT", 8080))
        site = web.TCPSite(runner, '0.0.0.0', port)
        await site.start()
        logger.info(f"Keep-alive web server started on port {port}")
    except Exception as e:
        logger.error(f"Failed to start web server: {e}")
