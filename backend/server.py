from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import asyncio
import subprocess
import sys

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="White Sky HR Bot Admin")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pydantic Models
class BotUser(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    telegram_id: int
    username: Optional[str] = ""
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""
    language: Optional[str] = None
    country: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class BotInteraction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    telegram_id: int
    action: str
    details: Optional[dict] = None
    timestamp: str

class DashboardStats(BaseModel):
    total_users: int
    users_by_country: dict
    users_by_language: dict
    recent_users: List[BotUser]
    interactions_today: int
    interactions_by_action: dict
    total_applications: int
    new_applications: int

class Application(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    telegram_id: int
    age: Optional[str] = None
    shift: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = "new"
    created_at: Optional[str] = None

class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

# API Routes
@api_router.get("/")
async def root():
    return {"message": "White Sky HR Bot Admin API"}

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats():
    """Get dashboard statistics"""
    # Total users
    total_users = await db.bot_users.count_documents({})
    
    # Users by country
    country_pipeline = [
        {"$match": {"country": {"$ne": None}}},
        {"$group": {"_id": "$country", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    country_cursor = db.bot_users.aggregate(country_pipeline)
    users_by_country = {}
    async for doc in country_cursor:
        users_by_country[doc["_id"]] = doc["count"]
    
    # Users by language
    language_pipeline = [
        {"$match": {"language": {"$ne": None}}},
        {"$group": {"_id": "$language", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    language_cursor = db.bot_users.aggregate(language_pipeline)
    users_by_language = {}
    async for doc in language_cursor:
        users_by_language[doc["_id"]] = doc["count"]
    
    # Recent users (last 10)
    recent_cursor = db.bot_users.find({}, {"_id": 0}).sort("created_at", -1).limit(10)
    recent_users = await recent_cursor.to_list(10)
    
    # Today's interactions
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    interactions_today = await db.bot_interactions.count_documents({
        "timestamp": {"$gte": today.isoformat()}
    })
    
    # Interactions by action
    action_pipeline = [
        {"$group": {"_id": "$action", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    action_cursor = db.bot_interactions.aggregate(action_pipeline)
    interactions_by_action = {}
    async for doc in action_cursor:
        interactions_by_action[doc["_id"]] = doc["count"]
    
    # Applications stats
    total_applications = await db.applications.count_documents({})
    new_applications = await db.applications.count_documents({"status": "new"})
    
    return DashboardStats(
        total_users=total_users,
        users_by_country=users_by_country,
        users_by_language=users_by_language,
        recent_users=recent_users,
        interactions_today=interactions_today,
        interactions_by_action=interactions_by_action,
        total_applications=total_applications,
        new_applications=new_applications
    )

@api_router.get("/users", response_model=List[BotUser])
async def get_users(
    skip: int = 0,
    limit: int = 50,
    country: Optional[str] = None,
    language: Optional[str] = None
):
    """Get all bot users with optional filtering"""
    query = {}
    if country:
        query["country"] = country
    if language:
        query["language"] = language
    
    cursor = db.bot_users.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit)
    users = await cursor.to_list(limit)
    return users

@api_router.get("/users/count")
async def get_users_count(
    country: Optional[str] = None,
    language: Optional[str] = None
):
    """Get total count of users"""
    query = {}
    if country:
        query["country"] = country
    if language:
        query["language"] = language
    
    count = await db.bot_users.count_documents(query)
    return {"count": count}

@api_router.get("/interactions")
async def get_interactions(
    skip: int = 0,
    limit: int = 100,
    action: Optional[str] = None,
    telegram_id: Optional[int] = None
):
    """Get bot interactions"""
    query = {}
    if action:
        query["action"] = action
    if telegram_id:
        query["telegram_id"] = telegram_id
    
    cursor = db.bot_interactions.find(query, {"_id": 0}).sort("timestamp", -1).skip(skip).limit(limit)
    interactions = await cursor.to_list(limit)
    return interactions

@api_router.get("/analytics/daily")
async def get_daily_analytics(days: int = 7):
    """Get daily user registrations for the last N days"""
    from datetime import timedelta
    
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start_date = today - timedelta(days=days)
    
    pipeline = [
        {
            "$match": {
                "created_at": {"$gte": start_date.isoformat()}
            }
        },
        {
            "$addFields": {
                "date": {"$substr": ["$created_at", 0, 10]}
            }
        },
        {
            "$group": {
                "_id": "$date",
                "count": {"$sum": 1}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    cursor = db.bot_users.aggregate(pipeline)
    daily_data = []
    async for doc in cursor:
        daily_data.append({"date": doc["_id"], "count": doc["count"]})
    
    return daily_data

@api_router.get("/bot/status")
async def get_bot_status():
    """Check if bot is running"""
    try:
        result = subprocess.run(
            ["pgrep", "-f", "telegram_bot.py"],
            capture_output=True,
            text=True
        )
        is_running = result.returncode == 0
        return {"status": "running" if is_running else "stopped", "is_running": is_running}
    except Exception as e:
        return {"status": "unknown", "error": str(e)}

@api_router.get("/applications")
async def get_applications(
    skip: int = 0,
    limit: int = 50,
    status: Optional[str] = None
):
    """Get all applications"""
    query = {}
    if status:
        query["status"] = status
    
    cursor = db.applications.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit)
    applications = await cursor.to_list(limit)
    
    # Enrich with user data
    for app in applications:
        user = await db.bot_users.find_one({"telegram_id": app["telegram_id"]}, {"_id": 0})
        if user:
            app["user"] = user
    
    return applications

@api_router.get("/applications/count")
async def get_applications_count(status: Optional[str] = None):
    """Get applications count"""
    query = {}
    if status:
        query["status"] = status
    count = await db.applications.count_documents(query)
    return {"count": count}

@api_router.patch("/applications/{telegram_id}/status")
async def update_application_status(telegram_id: int, status: str):
    """Update application status"""
    result = await db.applications.update_one(
        {"telegram_id": telegram_id},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Application not found")
    return {"success": True}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Start the telegram bot on server startup"""
    logger.info("Starting Telegram bot...")
    # Start bot in background
    asyncio.create_task(start_telegram_bot())

async def start_telegram_bot():
    """Import and run the telegram bot"""
    try:
        from telegram_bot import run_bot
        await run_bot()
    except Exception as e:
        logger.error(f"Failed to start telegram bot: {e}")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
