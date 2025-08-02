from fastapi import APIRouter, Request

from src.utils.log import setup_logger
logger = setup_logger("webhook", "webhook.log")
webhook_router = APIRouter()

@webhook_router.post("/webhook")
async def webhook(req:Request):
    data = await req.json()
    logger.info(data)