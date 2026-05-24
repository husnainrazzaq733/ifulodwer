from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from config import config
from database import db

settings_router = Router()

def is_admin(user_id: int) -> bool:
    return user_id in config.ADMINS

@settings_router.message(Command("addfbpage"))
async def cmd_addfbpage(message: Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split(maxsplit=3)
    if len(parts) < 4:
        await message.answer("Usage: /addfbpage <page_id> <access_token> <Page Name>")
        return
    page_id = parts[1]
    token = parts[2]
    page_name = parts[3]
    await db.add_fb_page(page_id, token, page_name)
    await message.answer(f"✅ Facebook Page '{page_name}' added successfully!")

@settings_router.message(Command("listfbpages"))
async def cmd_listfbpages(message: Message):
    if not is_admin(message.from_user.id): return
    pages = await db.get_fb_pages()
    if not pages:
        await message.answer("No Facebook pages configured. Use /addfbpage.")
        return
    
    res = "📋 **Configured Facebook Pages:**\n\n"
    for p in pages:
        res += f"- **{p['page_name']}** (ID: `{p['page_id']}`)\n"
    await message.answer(res)

@settings_router.message(Command("removefbpage"))
async def cmd_removefbpage(message: Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: /removefbpage <page_id>")
        return
    page_id = parts[1]
    await db.remove_fb_page(page_id)
    await message.answer(f"🗑️ Page ID {page_id} removed.")

@settings_router.message(Command("setinstagram"))
async def cmd_setinstagram(message: Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: /setinstagram <access_token>")
        return
    token = parts[1]
    config.INSTAGRAM_ACCESS_TOKEN = token
    await db.set_setting("INSTAGRAM_ACCESS_TOKEN", token)
    await message.answer("✅ Instagram Access Token updated.")

@settings_router.message(Command("setopenai"))
async def cmd_setopenai(message: Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: /setopenai <api_key>")
        return
    key = parts[1]
    config.OPENAI_API_KEY = key
    await db.set_setting("OPENAI_API_KEY", key)
    await message.answer("✅ OpenAI API Key updated.")
