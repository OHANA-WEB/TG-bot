import os
import logging
import asyncio
from datetime import datetime, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from motor.motor_asyncio import AsyncIOMotorClient
from translations import (
    TRANSLATIONS, LANGUAGES, COUNTRIES, 
    get_text, get_country_name, get_country_video,
    get_age_label, get_shift_label, AGE_GROUPS, SHIFTS
)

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

# HR Manager username to send notifications
HR_USERNAME = "Dima_HR_Job"

# Store for bot instance
bot_instance = None

async def save_user(telegram_id: int, username: str, first_name: str, last_name: str, **kwargs):
    """Save or update user in database"""
    user_data = {
        "telegram_id": telegram_id,
        "username": username,
        "first_name": first_name,
        "last_name": last_name,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    for key, value in kwargs.items():
        if value is not None:
            user_data[key] = value
    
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

async def save_application(telegram_id: int, application_data: dict):
    """Save completed application"""
    app_entry = {
        "telegram_id": telegram_id,
        **application_data,
        "status": "new",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.applications.insert_one(app_entry)
    return app_entry

def get_language_keyboard():
    """Create language selection keyboard"""
    keyboard = []
    for lang_code, lang_name in LANGUAGES.items():
        keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"lang_{lang_code}")])
    return InlineKeyboardMarkup(keyboard)

def get_country_keyboard(lang: str, with_back: bool = True):
    """Create country selection keyboard"""
    keyboard = []
    for country_code, country_data in COUNTRIES.items():
        name = country_data["name"].get(lang, country_data["name"]["en"])
        keyboard.append([InlineKeyboardButton(name, callback_data=f"country_{country_code}")])
    if with_back:
        keyboard.append([InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_language")])
    return InlineKeyboardMarkup(keyboard)

def get_age_keyboard(lang: str):
    """Create age selection keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "age_under_17"), callback_data="age_under_17")],
        [InlineKeyboardButton(get_text(lang, "age_17_35"), callback_data="age_17_35")],
        [InlineKeyboardButton(get_text(lang, "age_35_plus"), callback_data="age_35_plus")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_country")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_device_keyboard(lang: str):
    """Create device availability keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "device_yes"), callback_data="device_yes")],
        [InlineKeyboardButton(get_text(lang, "device_no"), callback_data="device_no")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_age")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_vacancy_keyboard(lang: str):
    """Create vacancy info continue keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_continue"), callback_data="vacancy_continue")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_device")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_salary_keyboard(lang: str):
    """Create salary info continue keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_continue"), callback_data="salary_continue")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_vacancy")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_duties_keyboard(lang: str):
    """Create duties info continue keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_continue"), callback_data="duties_continue")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_salary")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_not_sure_keyboard(lang: str):
    """Create 'not sure' question keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_continue"), callback_data="ready_continue")],
        [InlineKeyboardButton(get_text(lang, "btn_tell_more"), callback_data="tell_more")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_duties")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_shift_keyboard(lang: str):
    """Create shift selection keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "shift_day"), callback_data="shift_day")],
        [InlineKeyboardButton(get_text(lang, "shift_night"), callback_data="shift_night")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_not_sure")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_contact_keyboard(lang: str):
    """Create contact sharing keyboard (reply keyboard)"""
    keyboard = [
        [KeyboardButton(get_text(lang, "btn_share_contact"), request_contact=True)]
    ]
    return ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)

def get_main_menu_keyboard(lang: str):
    """Create main menu keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_about"), callback_data="menu_about")],
        [InlineKeyboardButton(get_text(lang, "btn_vacancy"), callback_data="menu_video")],
        [InlineKeyboardButton(get_text(lang, "btn_apply"), callback_data="menu_apply")],
        [InlineKeyboardButton(get_text(lang, "btn_language"), callback_data="menu_language")],
        [InlineKeyboardButton(get_text(lang, "btn_country"), callback_data="menu_country")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_keyboard(lang: str):
    """Create back to menu keyboard"""
    keyboard = [[InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="menu_back")]]
    return InlineKeyboardMarkup(keyboard)

async def send_hr_notification(context: ContextTypes.DEFAULT_TYPE, user_data: dict, application_data: dict):
    """Send notification to HR manager about new application"""
    try:
        lang = user_data.get("language", "en")
        
        # Format the notification message
        notification = get_text(lang, "hr_notification").format(
            name=f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip() or "N/A",
            username=user_data.get("username", "N/A"),
            phone=application_data.get("phone", "N/A"),
            telegram_id=user_data.get("telegram_id", "N/A"),
            country=get_country_name(user_data.get("country", ""), lang),
            age=get_age_label(application_data.get("age", ""), lang),
            shift=get_shift_label(application_data.get("shift", ""), lang),
            language=LANGUAGES.get(lang, lang),
            timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        )
        
        # Try to send to HR by username
        try:
            # We need to find the chat_id for the HR user
            # Since we can't directly message by username, we'll save to DB and HR can check admin panel
            # But we can try to send if HR has interacted with bot before
            hr_user = await db.bot_users.find_one({"username": HR_USERNAME})
            if hr_user:
                await context.bot.send_message(
                    chat_id=hr_user["telegram_id"],
                    text=notification
                )
                logger.info(f"HR notification sent to {HR_USERNAME}")
            else:
                logger.info(f"HR user {HR_USERNAME} not found in database. Application saved to DB.")
        except Exception as e:
            logger.error(f"Failed to send HR notification: {e}")
            
    except Exception as e:
        logger.error(f"Error preparing HR notification: {e}")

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
    
    # Clear any previous application state
    context.user_data.clear()
    
    await update.message.reply_text(
        get_text("en", "welcome"),
        reply_markup=get_language_keyboard()
    )

async def handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle shared contact"""
    user = update.effective_user
    contact = update.message.contact
    
    user_data = await get_user(user.id)
    lang = user_data.get("language", "en") if user_data else "en"
    
    # Save phone number
    phone = contact.phone_number if contact else "N/A"
    
    await save_user(
        telegram_id=user.id,
        username=user.username or "",
        first_name=user.first_name or "",
        last_name=user.last_name or "",
        phone=phone
    )
    
    # Get application data from context
    app_data = context.user_data.get("application", {})
    app_data["phone"] = phone
    
    # Save application
    await save_application(user.id, app_data)
    await log_interaction(user.id, "application_submitted", app_data)
    
    # Get updated user data
    user_data = await get_user(user.id)
    
    # Send confirmation to user
    await update.message.reply_text(
        get_text(lang, "contact_shared"),
        reply_markup=ReplyKeyboardRemove()
    )
    
    # Format final summary
    summary = get_text(lang, "final_summary").format(
        country=get_country_name(user_data.get("country", ""), lang),
        age=get_age_label(app_data.get("age", ""), lang),
        shift=get_shift_label(app_data.get("shift", ""), lang)
    )
    
    await update.message.reply_text(
        summary,
        reply_markup=get_main_menu_keyboard(lang)
    )
    
    # Send HR notification
    await send_hr_notification(context, user_data, app_data)
    
    await update.message.reply_text(get_text(lang, "application_sent"))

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
    
    # Initialize application data in context if not exists
    if "application" not in context.user_data:
        context.user_data["application"] = {}
    
    # === LANGUAGE SELECTION ===
    if data.startswith("lang_"):
        lang = data.replace("lang_", "")
        await save_user(
            telegram_id=user.id,
            username=user.username or "",
            first_name=user.first_name or "",
            last_name=user.last_name or "",
            language=lang
        )
        await log_interaction(user.id, "select_language", {"language": lang})
        
        await query.edit_message_text(
            get_text(lang, "select_country"),
            reply_markup=get_country_keyboard(lang, with_back=True)
        )
    
    # === COUNTRY SELECTION ===
    elif data.startswith("country_"):
        country = data.replace("country_", "")
        await save_user(
            telegram_id=user.id,
            username=user.username or "",
            first_name=user.first_name or "",
            last_name=user.last_name or "",
            country=country
        )
        await log_interaction(user.id, "select_country", {"country": country})
        
        user_data = await get_user(user.id)
        lang = user_data.get("language", "en")
        
        await query.edit_message_text(
            get_text(lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(lang)
        )
    
    # === MAIN MENU ===
    elif data == "menu_about":
        await log_interaction(user.id, "view_about")
        await query.edit_message_text(
            get_text(current_lang, "about_company"),
            reply_markup=get_back_keyboard(current_lang)
        )
    
    elif data == "menu_video":
        await log_interaction(user.id, "view_video", {"country": current_country})
        video_url = get_country_video(current_country) if current_country else "https://youtu.be/Ovp8hJF4pOw"
        await query.edit_message_text(
            f"{get_text(current_lang, 'watch_video')}\n\n{video_url}",
            reply_markup=get_back_keyboard(current_lang)
        )
    
    elif data == "menu_language":
        await query.edit_message_text(
            get_text(current_lang, "welcome"),
            reply_markup=get_language_keyboard()
        )
    
    elif data == "menu_country":
        await query.edit_message_text(
            get_text(current_lang, "select_country"),
            reply_markup=get_country_keyboard(current_lang)
        )
    
    elif data == "menu_back":
        await query.edit_message_text(
            get_text(current_lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(current_lang)
        )
    
    # === APPLICATION FLOW ===
    elif data == "menu_apply":
        await log_interaction(user.id, "start_application")
        context.user_data["application"] = {}
        await query.edit_message_text(
            get_text(current_lang, "select_age"),
            reply_markup=get_age_keyboard(current_lang)
        )
    
    # Age selection
    elif data.startswith("age_"):
        age = data.replace("age_", "")
        context.user_data["application"]["age"] = age
        await log_interaction(user.id, "select_age", {"age": age})
        
        if age == "under_17":
            await query.edit_message_text(
                get_text(current_lang, "age_rejected"),
                reply_markup=get_main_menu_keyboard(current_lang)
            )
        else:
            await query.edit_message_text(
                get_text(current_lang, "select_device"),
                reply_markup=get_device_keyboard(current_lang)
            )
    
    # Device selection
    elif data == "device_yes":
        context.user_data["application"]["has_device"] = True
        await log_interaction(user.id, "select_device", {"has_device": True})
        await query.edit_message_text(
            get_text(current_lang, "vacancy_intro"),
            reply_markup=get_vacancy_keyboard(current_lang)
        )
    
    elif data == "device_no":
        await log_interaction(user.id, "select_device", {"has_device": False})
        await query.edit_message_text(
            get_text(current_lang, "device_warning"),
            reply_markup=get_main_menu_keyboard(current_lang)
        )
    
    # Vacancy info continue
    elif data == "vacancy_continue":
        await query.edit_message_text(
            get_text(current_lang, "salary_info"),
            reply_markup=get_salary_keyboard(current_lang)
        )
    
    # Salary info continue
    elif data == "salary_continue":
        await query.edit_message_text(
            get_text(current_lang, "duties_info"),
            reply_markup=get_duties_keyboard(current_lang)
        )
    
    # Duties info continue
    elif data == "duties_continue":
        await query.edit_message_text(
            get_text(current_lang, "not_sure_yet"),
            reply_markup=get_not_sure_keyboard(current_lang)
        )
    
    # Not sure / Tell more
    elif data == "tell_more":
        # Show more details and continue option
        more_info = get_text(current_lang, "vacancy_intro") + "\n\n" + get_text(current_lang, "salary_info")
        await query.edit_message_text(
            more_info,
            reply_markup=get_not_sure_keyboard(current_lang)
        )
    
    # Ready to continue
    elif data == "ready_continue":
        await query.edit_message_text(
            get_text(current_lang, "select_shift"),
            reply_markup=get_shift_keyboard(current_lang)
        )
    
    # Shift selection
    elif data.startswith("shift_"):
        shift = data.replace("shift_", "")
        context.user_data["application"]["shift"] = shift
        await log_interaction(user.id, "select_shift", {"shift": shift})
        
        # Ask for contact
        await query.edit_message_text(get_text(current_lang, "request_contact"))
        await query.message.reply_text(
            "👇",
            reply_markup=get_contact_keyboard(current_lang)
        )
    
    # === BACK BUTTONS ===
    elif data == "back_language":
        await query.edit_message_text(
            get_text("en", "welcome"),
            reply_markup=get_language_keyboard()
        )
    
    elif data == "back_country":
        await query.edit_message_text(
            get_text(current_lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(current_lang)
        )
    
    elif data == "back_age":
        await query.edit_message_text(
            get_text(current_lang, "select_age"),
            reply_markup=get_age_keyboard(current_lang)
        )
    
    elif data == "back_device":
        await query.edit_message_text(
            get_text(current_lang, "select_device"),
            reply_markup=get_device_keyboard(current_lang)
        )
    
    elif data == "back_vacancy":
        await query.edit_message_text(
            get_text(current_lang, "vacancy_intro"),
            reply_markup=get_vacancy_keyboard(current_lang)
        )
    
    elif data == "back_salary":
        await query.edit_message_text(
            get_text(current_lang, "salary_info"),
            reply_markup=get_salary_keyboard(current_lang)
        )
    
    elif data == "back_duties":
        await query.edit_message_text(
            get_text(current_lang, "duties_info"),
            reply_markup=get_duties_keyboard(current_lang)
        )
    
    elif data == "back_not_sure":
        await query.edit_message_text(
            get_text(current_lang, "not_sure_yet"),
            reply_markup=get_not_sure_keyboard(current_lang)
        )

async def run_bot():
    """Run the telegram bot"""
    global bot_instance
    
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set!")
        return
    
    application = Application.builder().token(BOT_TOKEN).build()
    bot_instance = application.bot
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.CONTACT, handle_contact))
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
