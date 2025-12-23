import os
import logging
import asyncio
from datetime import datetime, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from motor.motor_asyncio import AsyncIOMotorClient
from translations import TRANSLATIONS, LANGUAGES, COUNTRIES, get_text, get_country_name, get_country_video

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
db_name = os.environ.get('DB_NAME', 'test_database')
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

# Bot token
BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')

async def save_user(telegram_id: int, username: str, first_name: str, last_name: str, language: str = None, country: str = None):
    """Save or update user in database"""
    user_data = {
        "telegram_id": telegram_id,
        "username": username,
        "first_name": first_name,
        "last_name": last_name,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    if language:
        user_data["language"] = language
    if country:
        user_data["country"] = country
    
    existing = await db.bot_users.find_one({"telegram_id": telegram_id})
    if existing:
        await db.bot_users.update_one(
            {"telegram_id": telegram_id},
            {"$set": user_data}
        )
    else:
        user_data["created_at"] = datetime.now(timezone.utc).isoformat()
        await db.bot_users.insert_one(user_data)
    
    return user_data

async def get_user(telegram_id: int):
    """Get user from database"""
    return await db.bot_users.find_one({"telegram_id": telegram_id}, {"_id": 0})

async def log_interaction(telegram_id: int, action: str, details: dict = None):
    """Log user interaction"""
    log_entry = {
        "telegram_id": telegram_id,
        "action": action,
        "details": details or {},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    await db.bot_interactions.insert_one(log_entry)

def get_language_keyboard():
    """Create language selection keyboard"""
    keyboard = []
    for lang_code, lang_name in LANGUAGES.items():
        keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"lang_{lang_code}")])
    return InlineKeyboardMarkup(keyboard)

def get_country_keyboard(lang: str):
    """Create country selection keyboard"""
    keyboard = []
    for country_code, country_data in COUNTRIES.items():
        name = country_data["name"].get(lang, country_data["name"]["en"])
        keyboard.append([InlineKeyboardButton(name, callback_data=f"country_{country_code}")])
    return InlineKeyboardMarkup(keyboard)

def get_main_menu_keyboard(lang: str):
    """Create main menu keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_about"), callback_data="menu_about")],
        [InlineKeyboardButton(get_text(lang, "btn_vacancy"), callback_data="menu_video")],
        [InlineKeyboardButton(get_text(lang, "btn_language"), callback_data="menu_language")],
        [InlineKeyboardButton(get_text(lang, "btn_country"), callback_data="menu_country")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_keyboard(lang: str):
    """Create back to menu keyboard"""
    keyboard = [[InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="menu_back")]]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    
    await save_user(
        telegram_id=user.id,
        username=user.username or "",
        first_name=user.first_name or "",
        last_name=user.last_name or ""
    )
    
    await log_interaction(user.id, "start")
    
    await update.message.reply_text(
        get_text("en", "welcome"),
        reply_markup=get_language_keyboard()
    )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback queries from inline keyboards"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    data = query.data
    
    # Get current user data
    user_data = await get_user(user.id)
    current_lang = user_data.get("language", "en") if user_data else "en"
    current_country = user_data.get("country") if user_data else None
    
    if data.startswith("lang_"):
        # Language selection
        lang = data.replace("lang_", "")
        await save_user(
            telegram_id=user.id,
            username=user.username or "",
            first_name=user.first_name or "",
            last_name=user.last_name or "",
            language=lang
        )
        await log_interaction(user.id, "select_language", {"language": lang})
        
        # Show country selection
        await query.edit_message_text(
            get_text(lang, "select_country"),
            reply_markup=get_country_keyboard(lang)
        )
    
    elif data.startswith("country_"):
        # Country selection
        country = data.replace("country_", "")
        await save_user(
            telegram_id=user.id,
            username=user.username or "",
            first_name=user.first_name or "",
            last_name=user.last_name or "",
            country=country
        )
        await log_interaction(user.id, "select_country", {"country": country})
        
        # Get updated user data
        user_data = await get_user(user.id)
        lang = user_data.get("language", "en")
        
        # Show main menu
        await query.edit_message_text(
            get_text(lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(lang)
        )
    
    elif data == "menu_about":
        # Show company info
        await log_interaction(user.id, "view_about")
        
        about_text = get_text(current_lang, "about_company")
        # Split message if too long
        if len(about_text) > 4000:
            parts = [about_text[i:i+4000] for i in range(0, len(about_text), 4000)]
            await query.edit_message_text(parts[0])
            for part in parts[1:]:
                await query.message.reply_text(part)
            await query.message.reply_text(
                get_text(current_lang, "main_menu"),
                reply_markup=get_main_menu_keyboard(current_lang)
            )
        else:
            await query.edit_message_text(
                about_text,
                reply_markup=get_back_keyboard(current_lang)
            )
    
    elif data == "menu_video":
        # Show video link
        await log_interaction(user.id, "view_video", {"country": current_country})
        
        video_url = get_country_video(current_country) if current_country else "https://youtu.be/Ovp8hJF4pOw"
        
        await query.edit_message_text(
            f"{get_text(current_lang, 'watch_video')}\n\n{video_url}",
            reply_markup=get_back_keyboard(current_lang)
        )
    
    elif data == "menu_language":
        # Show language selection
        await query.edit_message_text(
            get_text(current_lang, "welcome"),
            reply_markup=get_language_keyboard()
        )
    
    elif data == "menu_country":
        # Show country selection
        await query.edit_message_text(
            get_text(current_lang, "select_country"),
            reply_markup=get_country_keyboard(current_lang)
        )
    
    elif data == "menu_back":
        # Back to main menu
        await query.edit_message_text(
            get_text(current_lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(current_lang)
        )

async def run_bot():
    """Run the telegram bot"""
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set!")
        return
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    # Start polling
    logger.info("Starting bot...")
    await application.initialize()
    await application.start()
    await application.updater.start_polling(drop_pending_updates=True)
    
    # Keep running
    while True:
        await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(run_bot())
