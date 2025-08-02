import logging
from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler
import httpx

from src.bot.keyboards.inline_buttons import create_plan_buttons

from src.utils.log import setup_logger

logger = setup_logger(__name__, "service.log")

async def show_plan_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, service: str):
    """Show plan selection buttons"""
    logger.info(f"Showing plan selection for service: {service}")
    try:
        # Fetch plans from backend
        async with httpx.AsyncClient() as client:
            logger.debug(f"Fetching plans from backend for service: {service}")
            response = await client.get(f"http://localhost:8000/plans?service={service}")
            
            if response.status_code == 200:
                plans = response.json()
                logger.debug(f"Successfully fetched plans: {plans}")
                text = "🛠 Select the plan"
                keyboard = create_plan_buttons(plans, service)
                
                await update.callback_query.edit_message_text(text, reply_markup=keyboard)
                logger.info("Plan selection buttons displayed successfully")
            else:
                logger.error(f"Failed to fetch plans. Status code: {response.status_code}")
                await update.callback_query.edit_message_text("❌ Error loading plans. Please try again.")
                
    except Exception as e:
        logger.error(f"Plan selection error: {e}", exc_info=True)
        await update.callback_query.edit_message_text("❌ Error loading plans. Please try again.")

async def handle_plan_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle plan selection callback"""
    query = update.callback_query
    await query.answer()
    
    if not query.data.startswith('select_plan:'):
        logger.warning(f"Invalid callback data received: {query.data}")
        return
    
    parts = query.data.split(':')
    service = parts[1]
    plan_id = parts[2]
    
    logger.info(f"Plan selected - Service: {service}, Plan ID: {plan_id}")
    
    context.user_data['plan_id'] = plan_id
    context.user_data['state'] = 'duration_selection'
    
    # Import here to avoid circular imports
    from src.bot.handlers.duration_selection import show_duration_selection
    logger.debug("Transitioning to duration selection")
    await show_duration_selection(update, context)

def setup_plan_handlers(application):
    """Setup plan selection handlers"""
    logger.info("Setting up plan selection handlers")
    application.add_handler(CallbackQueryHandler(handle_plan_selection, pattern=r'^select_plan:'))
