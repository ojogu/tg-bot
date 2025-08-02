from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ChatMemberStatus
from src.utils.log import setup_logger

logger = setup_logger(__name__, "telegram.log")

async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Check if user is admin in the chat"""
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    if update.effective_chat.type == 'private':
        logger.info(f"User {user_id} checked admin status in private chat")
        return True
    
    try:
        chat_member = await context.bot.get_chat_member(chat_id, user_id)
        is_admin_user = chat_member.status in [ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
        logger.info(f"User {user_id} admin status check in chat {chat_id}: {is_admin_user}")
        return is_admin_user
    except Exception as e:
        logger.error(f"Failed to check admin status for user {user_id} in chat {chat_id}: {str(e)}")
        return False
