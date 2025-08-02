import logging
from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler

from src.bot.keyboards.inline_buttons import create_duration_buttons

from src.utils.log import setup_logger

logger = setup_logger(__name__, "service.log")


async def show_duration_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show duration selection buttons"""
    logger.info("Showing duration selection buttons")
    text = "⏳ Select the campaign duration"
    keyboard = create_duration_buttons()
    
    await update.callback_query.edit_message_text(text, reply_markup=keyboard)

async def handle_duration_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle duration selection callback"""
    query = update.callback_query
    await query.answer()
    
    if not query.data.startswith('select_duration:'):
        logger.warning(f"Invalid duration selection callback: {query.data}")
        return
    
    duration_hours = int(query.data.split(':')[1])
    context.user_data['duration'] = duration_hours
    context.user_data['state'] = 'campaign_active'
    
    logger.info(f"User selected duration: {duration_hours} hours")
    
    # Import here to avoid circular imports
    from src.bot.handlers.live_campaign import start_campaign
    await start_campaign(update, context)

def setup_duration_handlers(application):
    """Setup duration selection handlers"""
    logger.info("Setting up duration selection handlers")
    application.add_handler(CallbackQueryHandler(handle_duration_selection, pattern=r'^select_duration:'))
