from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_progress_bar(percentage: float, length: int = 15) -> str:
    """Generates a text-based progress bar."""
    filled_length = int(length * percentage // 100)
    bar = '█' * filled_length + '▒' * (length - filled_length)
    return f"[{bar}] {percentage:.1f}%"

def upload_options_kb(pages: list) -> InlineKeyboardMarkup:
    """Inline keyboard for upload options."""
    buttons = []
    if not pages:
        buttons.append([InlineKeyboardButton(text="⚠️ No FB Pages Configured", callback_data="ignore")])
    else:
        for p in pages:
            buttons.append([InlineKeyboardButton(text=f"🔵 FB: {p['page_name']}", callback_data=f"upfb_{p['page_id']}")])
        if len(pages) > 1:
            buttons.append([InlineKeyboardButton(text="✅ Upload to ALL FB Pages", callback_data="upfb_all")])
            
    buttons.append([InlineKeyboardButton(text="🟣 Upload to Instagram", callback_data="upig")])
    buttons.append([InlineKeyboardButton(text="❌ Cancel", callback_data="upload_cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def main_menu_kb() -> InlineKeyboardMarkup:
    """Admin main menu keyboard."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Stats", callback_data="menu_stats"),
                InlineKeyboardButton(text="📋 Queue", callback_data="menu_queue")
            ],
            [
                InlineKeyboardButton(text="⚙️ Settings", callback_data="menu_settings")
            ]
        ]
    )
