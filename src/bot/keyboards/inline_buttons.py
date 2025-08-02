from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from src.utils.log import setup_logger

logger = setup_logger(__name__, "service.log")


def create_service_buttons():
    """Create service selection inline keyboard"""
    logger.debug("Creating service selection buttons")
    buttons = [
        [InlineKeyboardButton("Dexscreener Ads", callback_data="select_service:ads")],
        [InlineKeyboardButton("Dexscreener Boosts", callback_data="select_service:boosts")],
        [InlineKeyboardButton("CTOTrends Trending", callback_data="select_service:trending")],
        [InlineKeyboardButton("Dexscreener Rank Bot", callback_data="select_service:rankbot")],
        [InlineKeyboardButton("Volume Bot", callback_data="select_service:volume")]
    ]
    logger.debug("Service buttons created successfully")
    return InlineKeyboardMarkup(buttons)

def create_plan_buttons(plans, service):
    """Create plan selection inline keyboard"""
    logger.debug(f"Creating plan buttons for service: {service}")
    buttons = []
    for plan in plans:
        button_text = f"{plan['name']}: ${plan['price_usd']}"
        callback_data = f"select_plan:{service}:{plan['id']}"
        buttons.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
    
    logger.debug(f"Created {len(buttons)} plan buttons")
    return InlineKeyboardMarkup(buttons)

def create_duration_buttons():
    """Create duration selection inline keyboard"""
    logger.debug("Creating duration selection buttons")
    buttons = [
        [
            InlineKeyboardButton("1 Hour", callback_data="select_duration:1"),
            InlineKeyboardButton("2 Hours", callback_data="select_duration:2"),
            InlineKeyboardButton("3 Hours", callback_data="select_duration:3"),
            InlineKeyboardButton("4 Hours", callback_data="select_duration:4")
        ]
    ]
    logger.debug("Duration buttons created successfully")
    return InlineKeyboardMarkup(buttons)
