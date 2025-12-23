# White Sky HR Bot - Requirements & Architecture

## Original Problem Statement
Build a Telegram HR bot for company White Sky with a web admin panel:
- Bot supports 4 languages: Ukrainian, Russian, English, Spanish
- Country/region selection: Ukraine, India, Nigeria, Venezuela, Argentina, Kazakhstan, Georgia
- Company information about White Sky (online chat manager positions)
- YouTube video links based on selected country
- Web panel for viewing statistics

## Architecture

### Backend (FastAPI + Python)
- **server.py** - Main API server with endpoints for dashboard statistics
- **telegram_bot.py** - Telegram bot logic using python-telegram-bot library (polling mode)
- **translations.py** - All translations in 4 languages

### Frontend (React)
- **Dashboard** - Statistics overview with charts (Recharts)
- **Users** - User list with filters and export

### Database (MongoDB)
- **bot_users** - Stores user info (telegram_id, language, country, timestamps)
- **bot_interactions** - Logs all user actions for analytics

## Completed Tasks
1. ✅ Telegram bot with language selection (EN, UK, RU, ES)
2. ✅ Country selection with YouTube links per region
3. ✅ Company information in all 4 languages
4. ✅ Web admin dashboard with statistics
5. ✅ Users page with filtering and CSV export
6. ✅ Bot status indicator in sidebar

## YouTube Links by Region
- Ukraine: https://youtu.be/tMeCqp0jCQE
- Kazakhstan: https://youtu.be/j9lNkJJGNH8
- Georgia: https://youtu.be/j9lNkJJGNH8
- India: https://youtu.be/Ovp8hJF4pOw
- Nigeria: https://youtu.be/Ovp8hJF4pOw
- Venezuela: https://youtu.be/Ovp8hJF4pOw
- Argentina: https://youtu.be/Ovp8hJF4pOw

## Next Action Items
1. Add more analytics (conversion funnel, retention)
2. Add ability to send broadcast messages to users
3. Add user segments and tagging
4. Integration with Google Sheets for HR workflow
5. Add webhook mode for production deployment

## Bot Username
The bot is running. Find it on Telegram using the token provided.
