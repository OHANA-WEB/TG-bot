import os
import logging
import asyncio
from datetime import datetime, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from motor.motor_asyncio import AsyncIOMotorClient
from translations import (
    TRANSLATIONS, LANGUAGES, COUNTRIES, 
    get_text, get_country_name, get_country_video, get_country_shifts,
    get_age_label, AGE_GROUPS, format_shift_text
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

# ============ KEYBOARDS ============

def get_language_keyboard():
    """Create language selection keyboard"""
    keyboard = []
    for lang_code, lang_name in LANGUAGES.items():
        keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"lang_{lang_code}")])
    return InlineKeyboardMarkup(keyboard)

def get_age_keyboard(lang: str):
    """Create age selection keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "age_under_17"), callback_data="age_under_17")],
        [InlineKeyboardButton(get_text(lang, "age_17_35"), callback_data="age_17_35")],
        [InlineKeyboardButton(get_text(lang, "age_35_plus"), callback_data="age_35_plus")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_to_language")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_country_keyboard(lang: str):
    """Create country selection keyboard"""
    keyboard = []
    for country_code, country_data in COUNTRIES.items():
        name = country_data["name"].get(lang, country_data["name"]["en"])
        keyboard.append([InlineKeyboardButton(name, callback_data=f"country_{country_code}")])
    keyboard.append([InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_to_age")])
    return InlineKeyboardMarkup(keyboard)

def get_device_keyboard(lang: str):
    """Create device availability keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "device_yes"), callback_data="device_yes")],
        [InlineKeyboardButton(get_text(lang, "device_no"), callback_data="device_no")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_to_country")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_info_continue_keyboard(lang: str, next_step: str, back_step: str):
    """Create continue keyboard for info blocks"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_continue"), callback_data=next_step)],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data=back_step)]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_shift_keyboard(lang: str, country: str):
    """Create shift selection keyboard with country-specific times"""
    shifts = get_country_shifts(country)
    day_text = get_text(lang, "shift_day").format(time=shifts["day"])
    night_text = get_text(lang, "shift_night").format(time=shifts["night"])
    
    keyboard = [
        [InlineKeyboardButton(day_text, callback_data="shift_day")],
        [InlineKeyboardButton(night_text, callback_data="shift_night")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_to_duties")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_video_keyboard(lang: str):
    """Create video confirmation keyboard"""
    keyboard = [
        [InlineKeyboardButton(get_text(lang, "btn_confirm_watched"), callback_data="video_confirmed")],
        [InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_to_shift")]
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
        [InlineKeyboardButton(get_text(lang, "btn_apply"), callback_data="menu_apply")],
        [InlineKeyboardButton(get_text(lang, "btn_about"), callback_data="menu_about")],
        [InlineKeyboardButton(get_text(lang, "btn_language"), callback_data="menu_language")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_keyboard(lang: str):
    """Create back to menu keyboard"""
    keyboard = [[InlineKeyboardButton(get_text(lang, "back_to_menu"), callback_data="back_to_main")]]
    return InlineKeyboardMarkup(keyboard)

# ============ HR NOTIFICATION ============

async def send_hr_notification(context: ContextTypes.DEFAULT_TYPE, user_data: dict, application_data: dict):
    """Send notification to HR manager about new application"""
    try:
        lang = user_data.get("language", "en")
        country = user_data.get("country", "")
        shifts = get_country_shifts(country)
        shift_key = application_data.get("shift", "day")
        shift_time = shifts.get(shift_key, "")
        shift_label = f"{'☀️ Day' if shift_key == 'day' else '🌙 Night'}: {shift_time}"
        
        notification = get_text("en", "hr_notification").format(
            name=f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip() or "N/A",
            username=user_data.get("username") or "N/A",
            phone=application_data.get("phone", "N/A"),
            telegram_id=user_data.get("telegram_id", "N/A"),
            country=get_country_name(country, "en"),
            age=get_age_label(application_data.get("age", ""), "en"),
            shift=shift_label,
            language=LANGUAGES.get(lang, lang),
            timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        )
        
        hr_user = await db.bot_users.find_one({"username": HR_USERNAME})
        if hr_user:
            await context.bot.send_message(
                chat_id=hr_user["telegram_id"],
                text=notification
            )
            logger.info(f"HR notification sent to {HR_USERNAME}")
        else:
            logger.info(f"HR user {HR_USERNAME} not found. Application saved to DB.")
            
    except Exception as e:
        logger.error(f"Error sending HR notification: {e}")

# ============ HANDLERS ============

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
    country = user_data.get("country", "") if user_data else ""
    
    phone = contact.phone_number if contact else "N/A"
    
    await save_user(
        telegram_id=user.id,
        username=user.username or "",
        first_name=user.first_name or "",
        last_name=user.last_name or "",
        phone=phone
    )
    
    app_data = context.user_data.get("application", {})
    app_data["phone"] = phone
    
    await save_application(user.id, app_data)
    await log_interaction(user.id, "application_submitted", app_data)
    
    user_data = await get_user(user.id)
    
    await update.message.reply_text(
        get_text(lang, "contact_shared"),
        reply_markup=ReplyKeyboardRemove()
    )
    
    # Get shift label with time
    shifts = get_country_shifts(country)
    shift_key = app_data.get("shift", "day")
    shift_time = shifts.get(shift_key, "")
    shift_label = f"{'☀️ Day' if shift_key == 'day' else '🌙 Night'}: {shift_time}"
    
    summary = get_text(lang, "final_summary").format(
        country=get_country_name(country, lang),
        age=get_age_label(app_data.get("age", ""), lang),
        shift=shift_label
    )
    
    await update.message.reply_text(
        summary,
        reply_markup=get_main_menu_keyboard(lang)
    )
    
    await send_hr_notification(context, user_data, app_data)

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback queries from inline keyboards"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    data = query.data
    
    user_data = await get_user(user.id)
    current_lang = user_data.get("language", "en") if user_data else "en"
    current_country = user_data.get("country", "") if user_data else ""
    
    if "application" not in context.user_data:
        context.user_data["application"] = {}
    
    # ===== STEP 1: LANGUAGE =====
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
        
        # Go to age selection
        await query.edit_message_text(
            get_text(lang, "select_age"),
            reply_markup=get_age_keyboard(lang)
        )
    
    # ===== STEP 2: AGE =====
    elif data.startswith("age_"):
        age = data.replace("age_", "")
        context.user_data["application"]["age"] = age
        await log_interaction(user.id, "select_age", {"age": age})
        
        if age == "under_17":
            # Reject under 17
            await query.edit_message_text(
                get_text(current_lang, "age_rejected"),
                reply_markup=get_main_menu_keyboard(current_lang)
            )
        else:
            # Go to country selection
            await query.edit_message_text(
                get_text(current_lang, "select_country"),
                reply_markup=get_country_keyboard(current_lang)
            )
    
    # ===== STEP 3: COUNTRY =====
    elif data.startswith("country_"):
        country = data.replace("country_", "")
        await save_user(
            telegram_id=user.id,
            username=user.username or "",
            first_name=user.first_name or "",
            last_name=user.last_name or "",
            country=country
        )
        context.user_data["application"]["country"] = country
        await log_interaction(user.id, "select_country", {"country": country})
        
        # Go to device check
        await query.edit_message_text(
            get_text(current_lang, "select_device"),
            reply_markup=get_device_keyboard(current_lang)
        )
    
    # ===== STEP 4: DEVICE =====
    elif data == "device_yes":
        context.user_data["application"]["has_device"] = True
        await log_interaction(user.id, "select_device", {"has_device": True})
        
        # Go to vacancy intro
        await query.edit_message_text(
            get_text(current_lang, "vacancy_intro"),
            reply_markup=get_info_continue_keyboard(current_lang, "to_salary", "back_to_device")
        )
    
    elif data == "device_no":
        await log_interaction(user.id, "select_device", {"has_device": False})
        await query.edit_message_text(
            get_text(current_lang, "device_warning"),
            reply_markup=get_main_menu_keyboard(current_lang)
        )
    
    # ===== STEP 5: VACANCY INFO =====
    elif data == "to_salary":
        await query.edit_message_text(
            get_text(current_lang, "salary_info"),
            reply_markup=get_info_continue_keyboard(current_lang, "to_duties", "back_to_vacancy")
        )
    
    # ===== STEP 6: DUTIES =====
    elif data == "to_duties":
        await query.edit_message_text(
            get_text(current_lang, "duties_info"),
            reply_markup=get_info_continue_keyboard(current_lang, "to_shift", "back_to_salary")
        )
    
    # ===== STEP 7: SHIFT SELECTION =====
    elif data == "to_shift":
        user_data = await get_user(user.id)
        country = user_data.get("country", "ukraine") if user_data else "ukraine"
        
        shifts_text = format_shift_text(current_lang, country)
        shift_prompt = get_text(current_lang, "select_shift").format(shifts=shifts_text)
        
        await query.edit_message_text(
            shift_prompt,
            reply_markup=get_shift_keyboard(current_lang, country)
        )
    
    elif data.startswith("shift_"):
        shift = data.replace("shift_", "")
        context.user_data["application"]["shift"] = shift
        await log_interaction(user.id, "select_shift", {"shift": shift})
        
        # Go to video
        user_data = await get_user(user.id)
        country = user_data.get("country", "ukraine") if user_data else "ukraine"
        video_url = get_country_video(country)
        
        video_text = get_text(current_lang, "video_prompt").format(video_url=video_url)
        
        await query.edit_message_text(
            video_text,
            reply_markup=get_video_keyboard(current_lang)
        )
    
    # ===== STEP 8: VIDEO CONFIRMATION =====
    elif data == "video_confirmed":
        await log_interaction(user.id, "video_confirmed")
        
        # Show contact intro block first
        await query.edit_message_text(
            get_text(current_lang, "contact_intro"),
            reply_markup=get_info_continue_keyboard(current_lang, "to_contact", "back_to_video")
        )
    
    # ===== STEP 9: CONTACT REQUEST =====
    elif data == "to_contact":
        await query.edit_message_text(get_text(current_lang, "request_contact"))
        await query.message.reply_text(
            "👇",
            reply_markup=get_contact_keyboard(current_lang)
        )
    
    # ===== BACK BUTTONS =====
    elif data == "back_to_language":
        await query.edit_message_text(
            get_text("en", "welcome"),
            reply_markup=get_language_keyboard()
        )
    
    elif data == "back_to_age":
        await query.edit_message_text(
            get_text(current_lang, "select_age"),
            reply_markup=get_age_keyboard(current_lang)
        )
    
    elif data == "back_to_country":
        await query.edit_message_text(
            get_text(current_lang, "select_country"),
            reply_markup=get_country_keyboard(current_lang)
        )
    
    elif data == "back_to_device":
        await query.edit_message_text(
            get_text(current_lang, "select_device"),
            reply_markup=get_device_keyboard(current_lang)
        )
    
    elif data == "back_to_vacancy":
        await query.edit_message_text(
            get_text(current_lang, "vacancy_intro"),
            reply_markup=get_info_continue_keyboard(current_lang, "to_salary", "back_to_device")
        )
    
    elif data == "back_to_salary":
        await query.edit_message_text(
            get_text(current_lang, "salary_info"),
            reply_markup=get_info_continue_keyboard(current_lang, "to_duties", "back_to_vacancy")
        )
    
    elif data == "back_to_duties":
        await query.edit_message_text(
            get_text(current_lang, "duties_info"),
            reply_markup=get_info_continue_keyboard(current_lang, "to_shift", "back_to_salary")
        )
    
    elif data == "back_to_shift":
        user_data = await get_user(user.id)
        country = user_data.get("country", "ukraine") if user_data else "ukraine"
        
        shifts_text = format_shift_text(current_lang, country)
        shift_prompt = get_text(current_lang, "select_shift").format(shifts=shifts_text)
        
        await query.edit_message_text(
            shift_prompt,
            reply_markup=get_shift_keyboard(current_lang, country)
        )
    
    elif data == "back_to_video":
        user_data = await get_user(user.id)
        country = user_data.get("country", "ukraine") if user_data else "ukraine"
        video_url = get_country_video(country)
        
        video_text = get_text(current_lang, "video_prompt").format(video_url=video_url)
        
        await query.edit_message_text(
            video_text,
            reply_markup=get_video_keyboard(current_lang)
        )
    
    elif data == "back_to_main":
        await query.edit_message_text(
            get_text(current_lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(current_lang)
        )
    
    # ===== MAIN MENU =====
    elif data == "menu_apply":
        context.user_data["application"] = {}
        await log_interaction(user.id, "start_application")
        
        # Start from age (language already selected)
        await query.edit_message_text(
            get_text(current_lang, "select_age"),
            reply_markup=get_age_keyboard(current_lang)
        )
    
    elif data == "menu_about":
        await log_interaction(user.id, "view_about")
        await query.edit_message_text(
            get_text(current_lang, "about_company"),
            reply_markup=get_back_keyboard(current_lang)
        )
    
    elif data == "menu_language":
        await query.edit_message_text(
            get_text(current_lang, "welcome"),
            reply_markup=get_language_keyboard()
        )

async def run_bot():
    """Run the telegram bot"""
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set!")
        return
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.CONTACT, handle_contact))
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    logger.info("Starting bot...")
    await application.initialize()
    await application.start()
    await application.updater.start_polling(drop_pending_updates=True)
    
    while True:
        await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(run_bot())
