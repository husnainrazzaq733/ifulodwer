import os
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import config
from utils.yt_dlp_wrapper import YTDlpWrapper
from utils.ui import get_progress_bar, upload_options_kb
from seo.openai_client import seo_client
from uploaders.facebook import fb_uploader
from uploaders.instagram import ig_uploader
from services.queue_manager import queue_manager
from services.video_processor import video_processor
from database import db
from utils.logger import logger
import aiohttp

async def upload_to_uguu(file_path: str) -> str:
    url = "https://uguu.se/upload"
    data = aiohttp.FormData()
    data.add_field('files[]', open(file_path, 'rb'), filename=os.path.basename(file_path))
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as response:
                result = await response.json()
                if result.get("success"):
                    public_url = result["files"][0]["url"]
                    return public_url
    except Exception as e:
        logger.error(f"Failed to upload to uguu: {e}")
    return None

process_router = Router()
yt_wrapper = YTDlpWrapper()

pending_uploads = {}



def is_admin(user_id: int) -> bool:
    return user_id in config.ADMINS

async def show_final_preview(message_or_callback, task_id: str):
    if task_id not in pending_uploads:
        return
        
    data = pending_uploads[task_id]
    file_path = data["file_path"]
    title = data["title"]
    description = data["description"]
    
    is_callback = isinstance(message_or_callback, CallbackQuery)
    msg_obj = message_or_callback.message if is_callback else message_or_callback
    
    try:
        caption = f"**Title:** {title}\n\n**Description:**\n{description}"
        fb_pages = await db.get_fb_pages()
        
        is_photo = file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
        
        if is_photo:
            photo = FSInputFile(file_path)
            sent_msg = await msg_obj.answer_photo(
                photo,
                caption=caption,
                parse_mode=None
            )
        else:
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            if file_size_mb > 49:
                sent_msg = await msg_obj.answer(
                    f"🎬 HD Video Ready! (Size: {file_size_mb:.1f}MB)\n(Video is too large for Telegram preview, but will upload in full HD to FB)\n\n{caption}",
                    parse_mode=None
                )
            else:
                video = FSInputFile(file_path)
                sent_msg = await msg_obj.answer_video(
                    video, 
                    caption=caption,
                    parse_mode=None
                )
            
        # Start Upload Automatically
        status_text = "\n\n🚀 **Uploading Automatically...**\n"
        sent_msg = await sent_msg.reply(status_text)
        
        # Facebook Upload
        if not fb_pages:
            status_text += "❌ No Facebook pages configured.\n"
        else:
            status_text += "**FB Upload Status:**\n"
            for p in fb_pages:
                if is_photo:
                    success, res = await fb_uploader.upload_photo(file_path, description, p['page_id'], p['access_token'])
                else:
                    success, res = await fb_uploader.upload_video(file_path, title, description, p['page_id'], p['access_token'])
                
                status_text += f"- {p['page_name']}: {'✅ Success' if success else '❌ Failed'}\n"
                if success:
                    await db.add_log(msg_obj.from_user.id, "upload", f"fb_{p['page_id']}", "success")
                else:
                    await db.add_log(msg_obj.from_user.id, "upload", f"fb_{p['page_id']}", "failed")

        # Instagram Upload
        status_text += "\n🟣 IG Upload: ⏳ Uploading to temporary server for IG...\n"
        await sent_msg.edit_text(status_text)
        
        public_url = await upload_to_uguu(file_path)
        if public_url:
            if is_photo:
                success, ig_res = await ig_uploader.upload_photo(public_url, description)
            else:
                success, ig_res = await ig_uploader.upload_reel(public_url, description)
                
            status_text = status_text.replace("⏳ Uploading to temporary server for IG...\n", "")
            status_text += f"🟣 IG Upload: {'✅ Success' if success else '❌ Failed'} ({ig_res})"
        else:
            status_text = status_text.replace("⏳ Uploading to temporary server for IG...\n", "")
            status_text += "\n🟣 IG Upload: ❌ Failed (Could not generate public URL)"
        
        await sent_msg.edit_text(status_text)
        
        try: os.remove(file_path)
        except: pass
        del pending_uploads[task_id]

    except Exception as e:
        logger.error(f"Failed to send video preview to Telegram: {e}")
        await msg_obj.answer(f"❌ Failed to send preview. Path: {file_path}", parse_mode=None)

async def process_video_task(message: Message, url: str):
    await db.add_log(message.from_user.id, "download", url, "started")
    status_msg = await message.answer(f"⏳ Starting download...\n\n{get_progress_bar(0)}")

    async def update_progress(percentage: float):
        try:
            await status_msg.edit_text(f"⏳ Downloading HD video...\n\n{get_progress_bar(percentage)}")
        except Exception:
            pass 

    try:
        info, file_path = await yt_wrapper.download_video(url, progress_callback=update_progress)
        await status_msg.edit_text("✅ HD Download complete! Generating AI SEO...")
    except Exception as e:
        logger.error(f"Download failed: {e}")
        await status_msg.edit_text(f"❌ Download failed: {e}")
        await db.add_log(message.from_user.id, "download", url, "failed")
        return

    original_title = info.get('title', 'Unknown')
    original_description = info.get('description', '')
    seo_data = await seo_client.generate_seo_metadata(original_title, original_description)
    
    title = seo_data.get('title', original_title)
    description = seo_data.get('description', original_description)
    hashtags = seo_data.get('hashtags', '')

    await status_msg.edit_text("✅ AI SEO Generated!")

    try:
        task_id = str(message.message_id)
        pending_uploads[task_id] = {
            "file_path": file_path,
            "title": title,
            "description": f"{description}\n\n{hashtags}"
        }

        await status_msg.delete()
        await show_final_preview(message, task_id)
        await db.add_log(message.from_user.id, "download", url, "success")

    except Exception as e:
        logger.error(f"Failed to complete video task: {e}")
        await message.answer(f"❌ Failed to complete video task. Path: {file_path}", parse_mode=None)

@process_router.message(F.video | F.document | F.photo)
async def handle_direct_upload(message: Message):
    if not is_admin(message.from_user.id): return
    if message.photo:
        file_id = message.photo[-1].file_id
        file_name = f"photo_{message.message_id}.jpg"
        is_photo = True
    elif message.video:
        file_id = message.video.file_id
        file_name = message.video.file_name or f"video_{message.message_id}.mp4"
        is_photo = False
    elif message.document and message.document.mime_type.startswith('video/'):
        file_id = message.document.file_id
        file_name = message.document.file_name
        is_photo = False
    elif message.document and message.document.mime_type.startswith('image/'):
        file_id = message.document.file_id
        file_name = message.document.file_name or f"image_{message.message_id}.jpg"
        is_photo = True
    else:
        return
        
    media_type = "Photo" if is_photo else "Video"
    await message.answer(f"🔄 {media_type} detected. Adding to queue...")
    await queue_manager.add_task(process_direct_media_task, message, file_id, file_name, is_photo)

async def process_direct_media_task(message: Message, file_id: str, file_name: str, is_photo: bool):
    await db.add_log(message.from_user.id, "download", "direct_upload", "started")
    media_type = "photo" if is_photo else "video"
    status_msg = await message.answer(f"⏳ Downloading {media_type} from Telegram...")
    
    if not os.path.exists("downloads"):
        os.makedirs("downloads")
    file_path = f"downloads/{file_name}"
    
    try:
        await message.bot.download(file=file_id, destination=file_path)
        await status_msg.edit_text(f"✅ {media_type.capitalize()} downloaded! Generating AI SEO...")
    except Exception as e:
        logger.error(f"Download failed: {e}")
        await status_msg.edit_text(f"❌ Download failed: {e}")
        await db.add_log(message.from_user.id, "download", "direct_upload", "failed")
        return

    # Use caption as original title/description if provided
    original_text = message.caption or message.text or f"Direct {media_type} upload from Telegram"
    seo_data = await seo_client.generate_seo_metadata(f"{media_type.capitalize()} Upload", original_text)
    
    title = seo_data.get('title', 'Generated Title')
    description = seo_data.get('description', original_text)
    hashtags = seo_data.get('hashtags', '')

    await status_msg.edit_text("✅ AI SEO Generated!")

    try:
        task_id = str(message.message_id)
        pending_uploads[task_id] = {
            "file_path": file_path,
            "title": title,
            "description": f"{description}\n\n{hashtags}"
        }

        await status_msg.delete()
        await show_final_preview(message, task_id)
        await db.add_log(message.from_user.id, "download", "direct_upload", "success")

    except Exception as e:
        logger.error(f"Failed to complete media task: {e}")
        await message.answer(f"❌ Failed to complete media task. Path: {file_path}", parse_mode=None)


@process_router.message(F.text.regexp(r'https?://[^\s]+'))
async def handle_url(message: Message):
    if not is_admin(message.from_user.id): return
    url = message.text
    await message.answer("🔄 URL detected. Adding to HD download queue...")
    await queue_manager.add_task(process_video_task, message, url)

@process_router.message(F.video)
async def handle_video(message: Message):
    if not is_admin(message.from_user.id): return
    file_id = message.video.file_id
    file_name = message.video.file_name or f"video_{message.message_id}.mp4"
    await message.answer("🔄 Video file detected. Adding to queue...")
    await queue_manager.add_task(process_direct_video_task, message, file_id, file_name)

@process_router.message(F.document)
async def handle_document(message: Message):
    if not is_admin(message.from_user.id): return
    if message.document.mime_type and message.document.mime_type.startswith('video/'):
        file_id = message.document.file_id
        file_name = message.document.file_name or f"video_{message.message_id}.mp4"
        await message.answer("🔄 Video document detected. Adding to queue...")
        await queue_manager.add_task(process_direct_video_task, message, file_id, file_name)




