import logging
import json
import asyncio
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import ContextTypes
import httpx
import redis.asyncio as redis

from src.utils.log import setup_logger

logger = setup_logger(__name__, "service.log")


async def start_campaign(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start the live campaign"""
    logger.info(f"Starting campaign for chat_id: {update.effective_chat.id}")
    try:
        # Generate wallet for campaign
        async with httpx.AsyncClient() as client:
            logger.debug("Requesting wallet generation")
            response = await client.post("http://localhost:8000/generate-wallet")
            
            if response.status_code == 200:
                wallet_data = response.json()
                wallet_address = wallet_data['address']
                logger.info(f"Wallet generated: {wallet_address}")
                
                # Get plan details
                logger.debug(f"Fetching plan details for service: {context.user_data['service']}, plan_id: {context.user_data['plan_id']}")
                plan_response = await client.get(
                    f"http://localhost:8000/plan-details?service={context.user_data['service']}&plan_id={context.user_data['plan_id']}"
                )
                
                if plan_response.status_code == 200:
                    plan_data = plan_response.json()
                    logger.info(f"Plan details fetched successfully: {plan_data['name']}")
                    
                    # Create campaign data
                    campaign_data = {
                        'token': context.user_data['token'],
                        'service': context.user_data['service'],
                        'plan': plan_data,
                        'duration_hours': context.user_data['duration'],
                        'wallet_address': wallet_address,
                        'target_sol': plan_data['price_sol'],
                        'start_time': datetime.now().isoformat(),
                        'end_time': (datetime.now() + timedelta(hours=context.user_data['duration'])).isoformat(),
                        'raised_sol': 0,
                        'contributors': []
                    }
                    
                    # Store in Redis
                    redis_client = redis.Redis.from_url("redis://localhost:6379", decode_responses=True)
                    chat_id = update.effective_chat.id
                    logger.debug(f"Storing campaign data in Redis for chat_id: {chat_id}")
                    await redis_client.set(f"campaign:{chat_id}", json.dumps(campaign_data))
                    
                    # Send campaign message
                    campaign_text = format_campaign_message(campaign_data)
                    message = await update.callback_query.edit_message_text(campaign_text, parse_mode='HTML',  disable_web_page_preview=True)
                    logger.info(f"Campaign message sent, message_id: {message.message_id}")
                    
                    # Pin the message
                    try:
                        await context.bot.pin_chat_message(chat_id, message.message_id)
                        logger.debug("Campaign message pinned successfully")
                    except Exception as e:
                        logger.warning(f"Could not pin message: {e}")
                    
                    # Start monitoring task
                    logger.info("Starting campaign monitoring task")
                    context.application.create_task(monitor_campaign(context, chat_id, message.message_id))
                    
                else:
                    logger.error(f"Plan details fetch failed with status: {plan_response.status_code}")
                    await update.callback_query.edit_message_text("❌ Error loading plan details.")
            else:
                logger.error(f"Wallet generation failed with status: {response.status_code}")
                await update.callback_query.edit_message_text("❌ Error generating wallet.")
                
    except Exception as e:
        logger.error(f"Campaign start error: {e}", exc_info=True)
        await update.callback_query.edit_message_text("❌ Error starting campaign.")

def format_campaign_message(campaign_data):
    """Format the campaign progress message"""
    logger.debug(f"Formatting campaign message for token: {campaign_data['token']['name']}")
    token = campaign_data['token']
    service_name = get_service_display_name(campaign_data['service'])
    plan_name = campaign_data['plan']['name']
    
    # Get full target and compute half of it
    # target_sol = campaign_data['target_sol']
    # half_target = target_sol / 2

    # # Use actual raised amount, but display starts from half_target
    # raised_sol = campaign_data['raised_sol']

    # # For display purposes, we want to show progress starting from halfway
    # # So the "effective raised" for display is at least half_target
    # display_raised = max(raised_sol, half_target)

    # # Calculate percentage: from half_target (50%) to target_sol (100%)
    # # When display_raised == half_target → 50%
    # # When display_raised == target_sol → 100%
    # progress_from_half = display_raised - half_target
    # remaining_range = target_sol - half_target
    # percentage = 50 + (progress_from_half / remaining_range) * 50

    # # Clamp to a maximum of 100%
    # percentage = min(percentage, 100)     
    
    # 💰 {display_raised} of {target_sol} SOL [{percentage:.2f}%]
    
    #real format 
    # Get target and raised values
    target_sol = campaign_data['target_sol']
    raised_sol = campaign_data['raised_sol']

    # Calculate progress percentage from 0 to 100%
    percentage = (raised_sol / target_sol * 100) if target_sol > 0 else 0

    # Clamp percentage to 100% max just in case
    percentage = min(percentage, 100)      
        
    #time computation
    # Read campaign duration in hours and compute total minutes
    total_minutes = campaign_data['duration_hours'] * 60

    # Show timer from 5 minutes less than actual total (e.g. start from 55 instead of 60) -5 
    display_total = total_minutes 

    # Calculate actual time left
    end_time = datetime.fromisoformat(campaign_data['end_time'])
    time_left = end_time - datetime.now()
    minutes_left = max(0, int(time_left.total_seconds() / 60))

    # Adjust display time proportionally
    display_minutes_left = max(0, int((minutes_left / total_minutes) * display_total))

    
    

    token_link = f"https://dexscreener.com/solana/{token['address']}"
    token_display = token["name"]
    service_display = service_name
    plan_display = plan_name
    return f"""<b>Chip-in is live for: <a href="{token_link}">{token_display}</a> {service_display} {plan_display}</b>


💰 {raised_sol} of {target_sol} SOL [{percentage:.2f}%]
⏳ {display_minutes_left} of {total_minutes} mins left

<code>{campaign_data['wallet_address']}</code>

✨ @chipinpaybot allows to pay together for anything
✔️ Goal met? The service is paid automatically
✖️ Not met? Everyone gets a refund. No risk!
❔ Start a new chip-in? Finish the current one first or type /cancel"""

def get_service_display_name(service):
    """Get display name for service"""
    service_names = {
        'ads': 'Dexscreener Ads',
        'boosts': 'Dexscreener Boosts', 
        'trending': 'CTOTrends Trending',
        'rankbot': 'Dexscreener Rank Bot',
        'volume': 'Volume Bot'
    }
    return service_names.get(service, service)

async def monitor_campaign(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int):
    """Monitor campaign progress and update message"""
    logger.info(f"Starting campaign monitoring for chat_id: {chat_id}")
    redis_client = redis.Redis.from_url("redis://localhost:6379", decode_responses=True)
    
    while True:
        try:
            campaign_json = await redis_client.get(f"campaign:{chat_id}")
            if not campaign_json:
                logger.info(f"Campaign data not found for chat_id: {chat_id}, stopping monitor")
                break

            campaign_data = json.loads(campaign_json)

            # Check if campaign ended
            end_time = datetime.fromisoformat(campaign_data['end_time'])
            if datetime.now() >= end_time:
                logger.info(f"Campaign timeout reached for chat_id: {chat_id}")
                await handle_campaign_timeout(context, chat_id, campaign_data, message_id)
                break

            # Check wallet balance
            logger.debug(f"Checking wallet balance for: {campaign_data['wallet_address']}")
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"http://localhost:8000/wallet-progress?wallet={campaign_data['wallet_address']}&target={campaign_data['target_sol']}"
                )

                if response.status_code == 200:
                    progress_data = response.json()
                    current_balance = progress_data['current_sol']

                    # Always update raised_sol and update Redis
                    campaign_data['raised_sol'] = current_balance
                    await redis_client.set(f"campaign:{chat_id}", json.dumps(campaign_data))

                    # Update message every 30 seconds
                    # Update message every 30 seconds
                    updated_text = format_campaign_message(campaign_data)
                    # DELETE previous message
                    try:
                        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
                        logger.debug(f"Deleted previous campaign message for chat_id: {chat_id}")
                    except Exception as e:
                        logger.warning(f"Could not delete old message: {e}")

                    # SEND a new message
                    try:
                        sent_msg = await context.bot.send_message(
                            chat_id=chat_id,
                            text=updated_text,
                            parse_mode="HTML",
                            disable_web_page_preview=True
                        )
                        message_id = sent_msg.message_id  # 🔁 Save this for the next loop
                        logger.debug(f"Sent new campaign message for chat_id: {chat_id}")
                    except Exception as e:
                        logger.warning(f"Could not send new message: {e}")

                    # Check if goal met
                    if current_balance >= campaign_data['target_sol']:
                        logger.info(f"Campaign goal met for chat_id: {chat_id}")
                        await handle_campaign_success(context, chat_id, campaign_data, message_id)
                        break

            await asyncio.sleep(30)  # Wait before next check

            
        except Exception as e:
            logger.error(f"Campaign monitoring error: {e}", exc_info=True)
            await asyncio.sleep(30)

async def handle_campaign_success(context: ContextTypes.DEFAULT_TYPE, chat_id: int, campaign_data: dict, message_id: int):
    """Handle successful campaign completion"""
    logger.info(f"Processing successful campaign for chat_id: {chat_id}")
    try:
        # Finalize payment via backend
        async with httpx.AsyncClient() as client:
            logger.debug("Sending finalize-payment request")
            response = await client.post(
                "http://localhost:8000/finalize-payment",
                json={
                    'wallet_address': campaign_data['wallet_address'],
                    'service': campaign_data['service'],
                    'plan_id': campaign_data['plan']['id'],
                    'token': campaign_data['token']
                }
            )
            
            if response.status_code == 200:
                logger.info("Payment finalized successfully")
                success_text = "✅ Goal met! Campaign complete. Service payment has been processed automatically."
            else:
                logger.warning(f"Payment finalization failed with status: {response.status_code}")
                success_text = "✅ Goal met! Campaign complete. Please contact support for service activation."
        
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=success_text
        )
        
        # Clean up campaign data
        redis_client = redis.Redis.from_url("redis://localhost:6379", decode_responses=True)
        await redis_client.delete(f"campaign:{chat_id}")
        logger.info(f"Campaign data cleaned up for chat_id: {chat_id}")
        
    except Exception as e:
        logger.error(f"Campaign success handling error: {e}", exc_info=True)

async def handle_campaign_timeout(context: ContextTypes.DEFAULT_TYPE, chat_id: int, campaign_data: dict, message_id: int):
    """Handle campaign timeout"""
    logger.info(f"Processing campaign timeout for chat_id: {chat_id}")
    try:
        timeout_text = "⛔ Time's up. Money remains in wallet for verification. Contributors can request refunds if needed."
        
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=timeout_text
        )
        
        # Clean up campaign data
        redis_client = redis.Redis.from_url("redis://localhost:6379", decode_responses=True)
        await redis_client.delete(f"campaign:{chat_id}")
        logger.info(f"Campaign data cleaned up for chat_id: {chat_id}")
        
    except Exception as e:
        logger.error(f"Campaign timeout handling error: {e}", exc_info=True)

def setup_campaign_handlers(application):
    """Setup campaign-related handlers"""
    logger.info("Campaign handlers initialized")
    pass  # Handlers are called directly from other modules
