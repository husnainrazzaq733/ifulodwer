import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from config import config
from database.db import init_db
from handlers.admin import admin_router
from handlers.process_url import process_router
from handlers.settings import settings_router
from services.queue_manager import queue_manager
from utils.logger import logger

async def main():
    logger.info("Starting bot...")
    
    # Start the background queue worker
    queue_manager.start_worker()
    
    # Start the background web server for Replit
    from keep_alive import keep_alive
    keep_alive()

    # Initialize database
    await init_db()
    
    # Auto-add Facebook page from .env to database
    if config.FACEBOOK_PAGE_ID and config.FACEBOOK_ACCESS_TOKEN and config.FACEBOOK_PAGE_ID != "your_facebook_page_id_here":
        from database import db
        await db.add_fb_page(config.FACEBOOK_PAGE_ID, config.FACEBOOK_ACCESS_TOKEN, "Default Page from .env")
        logger.info("Synced Facebook Page from .env to database.")
    
    if not config.BOT_TOKEN or config.BOT_TOKEN == "your_telegram_bot_token_here":
        logger.error("BOT_TOKEN is missing or invalid in .env file!")
        return

    # Initialize bot and dispatcher
    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode='Markdown'))
    dp = Dispatcher()
    
    # Register routers
    dp.include_router(admin_router)
    dp.include_router(process_router)
    dp.include_router(settings_router)
    
    logger.info("Bot is polling...")
    # Start polling
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
