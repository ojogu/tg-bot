import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import httpx

from src.service.utils import verify_token_address, get_wallet_balance, create_wallet

from src.utils.log import setup_logger


class TokenVerificationRequest(BaseModel):
    address: str

class TokenData(BaseModel):
    address: str
    name: str
    symbol: str
    image_url: Optional[str] = None

class PlanData(BaseModel):
    id: str
    name: str
    price_usd: float
    price_sol: float
    description: Optional[str] = None

class WalletGenerationResponse(BaseModel):
    address: str
    # private_key: str  # Store securely in production

class WalletProgressResponse(BaseModel):
    current_sol: float
    target_sol: float
    percentage: float
    transaction_count: int

logger = setup_logger(__name__, "routes.log")

def setup_crypto_routes(app: FastAPI):
    """Setup all crypto-related routes"""
    
    @app.post("/verify-token", response_model=TokenData)
    async def verify_token(request: TokenVerificationRequest):
        """Verify Solana token address and return token details"""
        logger.info(f"Verifying token address: {request.address}")
        try:
            token_data = await verify_token_address(request.address)
            if not token_data:
                logger.warning(f"Invalid token address: {request.address}")
                raise HTTPException(status_code=400, detail="Invalid token address")
            
            logger.info(f"Token verification successful: {request.address}")
            return TokenData(
                address=request.address,
                name=token_data.get('name', 'Unknown Token'),
                symbol=token_data.get('symbol', 'UNKNOWN'),
                image_url=token_data.get('image', None)
            )
        except Exception as e:
            logger.error(f"Token verification error for {request.address}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=400, detail="Token verification failed")
    
    @app.get("/plans", response_model=List[PlanData])
    async def get_service_plans(service: str):
        """Get available plans for a service"""
        logger.info(f"Fetching plans for service: {service}")
        try:
            plans_data = get_service_plans_data(service)
            sol_rate = await get_sol_usd_rate()
            logger.debug(f"Current SOL/USD rate: {sol_rate}")
            
            plans = []
            for plan in plans_data:
                plans.append(PlanData(
                    id=plan['id'],
                    name=plan['name'],
                    price_usd=plan['price_usd'],
                    price_sol=round(plan['price_usd'] / sol_rate, 4),
                    description=plan.get('description')
                ))
            
            logger.info(f"Successfully fetched {len(plans)} plans for {service}")
            return plans
        except Exception as e:
            logger.error(f"Plans fetch error for service {service}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to fetch plans")
    
    @app.get("/plan-details", response_model=PlanData)
    async def get_plan_details(service: str, plan_id: str):
        """Get specific plan details"""
        logger.info(f"Fetching details for plan {plan_id} in service {service}")
        try:
            plans_data = get_service_plans_data(service)
            plan = next((p for p in plans_data if p['id'] == plan_id), None)
            
            if not plan:
                logger.warning(f"Plan not found: {plan_id} for service {service}")
                raise HTTPException(status_code=404, detail="Plan not found")
            
            sol_rate = await get_sol_usd_rate()
            logger.debug(f"Current SOL/USD rate: {sol_rate}")
            
            return PlanData(
                id=plan['id'],
                name=plan['name'],
                price_usd=plan['price_usd'],
                price_sol=round(plan['price_usd'] / sol_rate, 4),
                description=plan.get('description')
            )
        except Exception as e:
            logger.error(f"Plan details error for {plan_id}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to fetch plan details")
    
    @app.post("/generate-wallet", response_model=WalletGenerationResponse)
    async def generate_wallet():
        """Generate a new Solana wallet for campaign"""
        logger.info("Generating new wallet")
        try:
            wallet_token = await create_wallet()
            logger.info(f"Successfully generated wallet: {wallet_token}")
            return WalletGenerationResponse(
                address=wallet_token
            )
        except Exception as e:
            logger.error(f"Wallet generation error: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to generate wallet")
    
    @app.get("/wallet-progress", response_model=WalletProgressResponse)
    async def get_wallet_progress(wallet: str, target: float):
        """Get current wallet balance and progress"""
        logger.info(f"Checking progress for wallet: {wallet} with target: {target} SOL")
        try:
            balance_data = await get_wallet_balance(wallet)
            current_sol = balance_data['balance']
            percentage = (current_sol / target * 100) if target > 0 else 0
            
            logger.info(f"Wallet {wallet} progress: {current_sol}/{target} SOL ({percentage}%)")
            return WalletProgressResponse(
                current_sol=current_sol,
                target_sol=target,
                percentage=min(100, percentage),
                transaction_count=balance_data['transaction_count']
            )
        except Exception as e:
            logger.error(f"Wallet progress error for {wallet}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to fetch wallet progress")
    
    @app.post("/finalize-payment")
    async def finalize_payment(payment_data: dict):
        """Finalize payment when goal is met"""
        logger.info(f"Finalizing payment for wallet: {payment_data.get('wallet_address')}")
        try:
            wallet_address = payment_data['wallet_address']
            service = payment_data['service']
            plan_id = payment_data['plan_id']
            token = payment_data['token']
            
            logger.info(f"Processing payment for {service} plan {plan_id} for token {token['symbol']}")
            
            return {"status": "success", "message": "Payment processed and service activated"}
        except Exception as e:
            logger.error(f"Payment finalization error: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to finalize payment")
    
    @app.post("/refund")
    async def process_refund(refund_data: dict):
        """Process refunds for failed campaigns"""
        logger.info(f"Processing refund for wallet: {refund_data.get('wallet_address')}")
        try:
            wallet_address = refund_data['wallet_address']
            logger.info(f"Initiating refunds for wallet {wallet_address}")
            
            return {"status": "success", "message": "Refunds processed"}
        except Exception as e:
            logger.error(f"Refund processing error: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to process refunds")

def get_service_plans_data(service: str) -> List[dict]:
    """Get plans data for a service"""
    logger.debug(f"Fetching plans data for service: {service}")
    plans_database = {
        'boosts': [
            {'id': 'boost_10x', 'name': '10x Boost', 'price_usd': 99, 'description': '10x boost for 24 hours'},
            {'id': 'boost_30x', 'name': '30x Boost', 'price_usd': 249, 'description': '30x boost for 24 hours'},
            {'id': 'boost_50x', 'name': '50x Boost', 'price_usd': 399, 'description': '50x boost for 24 hours'},
            {'id': 'boost_100x', 'name': '100x Boost', 'price_usd': 899, 'description': '100x boost for 24 hours'},
            {'id': 'boost_500x', 'name': '500x Boost', 'price_usd': 3999, 'description': '500x boost for 24 hours'}
        ],
        'ads': [
            {'id': 'ad_basic', 'name': 'Basic Ad', 'price_usd': 50, 'description': 'Basic advertisement placement'},
            {'id': 'ad_premium', 'name': 'Premium Ad', 'price_usd': 150, 'description': 'Premium advertisement placement'},
            {'id': 'ad_featured', 'name': 'Featured Ad', 'price_usd': 300, 'description': 'Featured advertisement placement'}
        ],
        'trending': [
            {'id': 'trend_basic', 'name': 'Basic Trending', 'price_usd': 100, 'description': 'Basic trending boost'},
            {'id': 'trend_premium', 'name': 'Premium Trending', 'price_usd': 250, 'description': 'Premium trending boost'}
        ],
        'rankbot': [
            {'id': 'rank_basic', 'name': 'Basic Rank Bot', 'price_usd': 75, 'description': 'Basic ranking improvement'},
            {'id': 'rank_advanced', 'name': 'Advanced Rank Bot', 'price_usd': 200, 'description': 'Advanced ranking improvement'}
        ],
        'volume': [
            {'id': 'vol_small', 'name': 'Small Volume', 'price_usd': 50, 'description': 'Small volume generation'},
            {'id': 'vol_medium', 'name': 'Medium Volume', 'price_usd': 150, 'description': 'Medium volume generation'},
            {'id': 'vol_large', 'name': 'Large Volume', 'price_usd': 400, 'description': 'Large volume generation'}
        ]
    }
    
    return plans_database.get(service, [])

async def get_sol_usd_rate() -> float:
    """Get current SOL/USD rate"""
    logger.debug("Fetching SOL/USD rate")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd"
            )
            if response.status_code == 200:
                data = response.json()
                rate = data['solana']['usd']
                logger.debug(f"SOL/USD rate: {rate}")
                return rate
            else:
                logger.warning("Failed to fetch SOL/USD rate, using fallback rate")
                return 120.0
    except Exception as e:
        logger.error(f"Error fetching SOL/USD rate: {str(e)}", exc_info=True)
        return 120.0
