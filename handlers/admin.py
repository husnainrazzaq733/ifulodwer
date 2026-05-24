from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from config import config
from database import db
from services.queue_manager import queue_manager
from utils.ui import main_menu_kb

admin_router = Router()

def is_admin(user_id: int) -> bool:
    return user_id in config.ADMINS

@admin_router.message(Command("start"))
async def cmd_start(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Unauthorized access. This bot is for admins only.")
        return
    await message.answer(
        "👋 Welcome to the Advanced Telegram Automation Bot!\n\n"
        "Send me any social media video URL and I will download, generate AI SEO, and auto-upload it to your pages.",
        reply_markup=main_menu_kb()
    )

@admin_router.message(Command("stats"))
async def cmd_stats(message: Message):
    if not is_admin(message.from_user.id): return
    stats = await db.get_stats()
    await message.answer(f"📊 **Bot Statistics**\n\n"
                         f"📥 Total Downloads: {stats['total_downloads']}\n"
                         f"📤 Successful Uploads: {stats['successful_uploads']}")

@admin_router.message(Command("queue"))
async def cmd_queue(message: Message):
    if not is_admin(message.from_user.id): return
    qsize = queue_manager.queue.qsize()
    await message.answer(f"📋 **Current Queue**\n\nItems waiting: {qsize}")

@admin_router.callback_query(F.data.startswith("menu_"))
async def handle_menu_callbacks(callback: CallbackQuery):
    if not is_admin(callback.from_user.id): return
    action = callback.data.split("_")[1]
    
    if action == "stats":
        stats = await db.get_stats()
        await callback.message.edit_text(f"📊 **Bot Statistics**\n\n📥 Total Downloads: {stats['total_downloads']}\n📤 Successful Uploads: {stats['successful_uploads']}", reply_markup=main_menu_kb())
    elif action == "queue":
        qsize = queue_manager.queue.qsize()
        await callback.message.edit_text(f"📋 **Current Queue**\n\nItems waiting: {qsize}", reply_markup=main_menu_kb())
    elif action == "settings":
        await callback.message.edit_text("⚙️ **Settings**\n\nUse commands to update:\n/setfacebook [token]\n/setinstagram [token]\n/setopenai [token]", reply_markup=main_menu_kb())
    
    await callback.answer()
