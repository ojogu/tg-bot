import logging
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, MessageHandler, filters
import httpx
import redis.asyncio as redis

from src.bot.utils.admin_check import is_admin
from src.utils.log import setup_logger

logger = setup_logger(__name__, "telegram.log")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    logger.info(f"Start command received from user {user.id} in chat {chat_id}")
    
    if not await is_admin(update, context):
        logger.warning(f"Non-admin user {user.id} attempted to start campaign in chat {chat_id}")
        await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="❌ Only admins can start campaigns.",
        parse_mode="HTML"
    )
        # await update.message.reply_text("❌ Only admins can start campaigns.")
        return
    
    redis_client = redis.Redis.from_url("redis://localhost:6379", decode_responses=True)
    active_campaign = await redis_client.get(f"campaign:{chat_id}")
    
    if active_campaign:
        logger.info(f"Active campaign already exists for chat {chat_id}")
        await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="❓ Start a new chip-in? Finish the current one first or type /cancel",
        parse_mode="HTML"
        )
        # await update.message.reply_text("❓ Start a new chip-in? Finish the current one first or type /cancel")
        return
    
    logger.info(f"Starting new campaign setup for chat {chat_id}")
    welcome_text = """Chip-in Bot allows to pay together for services like Dexscreener Boosts, Ads, Volume Bots, and more!

Pick a service, set a duration, and go.

✔️ Goal met? The service is paid automatically
✖️ Not met? Everyone gets a refund. No risk!

❔ Enter Token Address to start:"""
    
    # await update.message.reply_text(welcome_text)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=welcome_text,
        parse_mode="HTML"
        )
    context.user_data['state'] = 'waiting_token'
    logger.debug(f"Set state to 'waiting_token' for user {user.id}")

async def handle_token_address(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle token address input"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    if context.user_data.get('state') != 'waiting_token':
        logger.debug(f"Ignoring message from user {user.id}: not in token waiting state")
        return
    
    token_address = update.message.text.strip()
    logger.info(f"Received token address '{token_address}' from user {user.id} in chat {chat_id}")
    
    try:
        async with httpx.AsyncClient() as client:
            logger.debug(f"Verifying token address: {token_address}")
            response = await client.post(
                "http://localhost:8000/verify-token",
                json={"address": token_address}
            )
            
            if response.status_code == 200:
                token_data = response.json()
                context.user_data['token'] = token_data
                context.user_data['state'] = 'service_selection'
                logger.info(f"Token verification successful for address {token_address}")
                
                from src.bot.handlers.service_selection import show_service_selection
                await show_service_selection(update, context)
            else:
                logger.warning(f"Token verification failed for address {token_address}: {response.status_code}")
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="❌ Entered token address is not valid. Try again /start",
                    parse_mode="HTML"
                    )
                # await update.message.reply_text("❌ Entered token address is not valid. Try again /start")
                context.user_data.clear()
                
    except Exception as e:
        logger.error(f"Token verification error for address {token_address}: {str(e)}", exc_info=True)
        await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="❌ Error verifying token. Please try again /start",
                    parse_mode="HTML"
                    )
        # await update.message.reply_text("❌ Error verifying token. Please try again /start")
        context.user_data.clear()

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /cancel command"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    logger.info(f"Cancel command received from user {user.id} in chat {chat_id}")
    
    if not await is_admin(update, context):
        logger.warning(f"Non-admin user {user.id} attempted to cancel campaign in chat {chat_id}")
        return
    
    redis_client = redis.Redis.from_url("redis://localhost:6379", decode_responses=True)
    
    campaign_data = await redis_client.get(f"campaign:{chat_id}")
    if campaign_data:
        await redis_client.delete(f"campaign:{chat_id}")
        logger.info(f"Campaign cancelled successfully in chat {chat_id}")
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="✅ Campaign cancelled successfully.",
            parse_mode="HTML"
            )
        # await update.message.reply_text("✅ Campaign cancelled successfully.")
    else:
        logger.info(f"No active campaign to cancel in chat {chat_id}")
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="❌ No active campaign to cancel.",
            parse_mode="HTML"
            )
        # await update.message.reply_text("❌ No active campaign to cancel.")
    
    context.user_data.clear()
    logger.debug(f"Cleared user data for user {user.id}")

def setup_start_handlers(application):
    """Setup start-related handlers"""
    logger.info("Setting up start-related handlers")
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_token_address))
