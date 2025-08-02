import os
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from telegram import Update
from telegram.ext import Application
import redis 
from src.utils.config import config

from src.bot.handlers.start import setup_start_handlers
from src.bot.handlers.service_selection import setup_service_handlers
from src.bot.handlers.plan_selection import setup_plan_handlers
from src.bot.handlers.duration_selection import setup_duration_handlers
from src.bot.handlers.live_campaign import setup_campaign_handlers
from src.service.crypto_service import setup_crypto_routes

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Global variables
telegram_app = None
redis_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan events"""
    global telegram_app, redis_client
    
    # Initialize Redis
    redis_client = redis.Redis(
        host=os.getenv('REDIS_HOST', 'localhost'),
        port=int(os.getenv('REDIS_PORT', 6379)),
        decode_responses=True
    )
    
    # Initialize Telegram bot
    telegram_app = Application.builder().token(config.TELEGRAM_API).build()
    
    # Setup handlers
    setup_start_handlers(telegram_app)
    setup_service_handlers(telegram_app)
    setup_plan_handlers(telegram_app)
    setup_duration_handlers(telegram_app)
    setup_campaign_handlers(telegram_app)
    
    # Initialize the application
    await telegram_app.initialize()
    await telegram_app.start()
    
    yield
    
    # Cleanup
    await telegram_app.stop()
    await telegram_app.shutdown()
    await redis_client.close()

# Create FastAPI app
app = FastAPI(lifespan=lifespan)

# Setup crypto routes
setup_crypto_routes(app)

@app.post("/webhook")
async def webhook(request: Request):
    """Telegram webhook endpoint"""
    try:
        json_data = await request.json()
        update = Update.de_json(json_data, telegram_app.bot)
        await telegram_app.process_update(update)
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
