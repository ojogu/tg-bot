import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler

from src.bot.keyboards.inline_buttons import create_service_buttons

from src.utils.log import setup_logger

logger = setup_logger(__name__, "service.log")


async def show_service_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show service selection buttons"""
    logger.info(f"Showing service selection to user {update.effective_user.id}")
    
    text = 'Which service do you want to <b>pay</b> for <b>together</b>?'
    keyboard = create_service_buttons()
    
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

async def handle_service_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle service selection callback"""
    query = update.callback_query
    await query.answer()
    
    if not query.data.startswith('select_service:'):
        logger.warning(f"Invalid service selection callback data: {query.data}")
        return
    
    service = query.data.split(':')[1]
    context.user_data['service'] = service
    context.user_data['state'] = 'plan_selection'
    
    logger.info(f"User {update.effective_user.id} selected service: {service}")
    
    # Import here to avoid circular imports
    from src.bot.handlers.plan_selection import show_plan_selection
    await show_plan_selection(update, context, service)

def setup_service_handlers(application):
    """Setup service selection handlers"""
    logger.info("Setting up service selection handlers")
    application.add_handler(CallbackQueryHandler(handle_service_selection, pattern=r'^select_service:'))
