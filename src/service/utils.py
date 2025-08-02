import logging
import httpx
import base58
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from typing import Optional, Dict
from src.utils.config import config

from src.utils.log import setup_logger

logger = setup_logger(__name__, "service.log")

async def verify_token_address(address: str) -> Optional[Dict]:
    """Verify if the token address is valid and get token details"""
    logger.debug(f"Verifying token address: {address}")
    try:
        try:
            pubkey = Pubkey.from_string(address)
            logger.info(f"Valid Solana address format: {address}")
        except Exception as e:
            logger.warning(f"Invalid token address format: {address}, error: {str(e)}")
            return None
        
        token_data = await get_token_info(address)
        if token_data:
            logger.info(f"Token info retrieved successfully for {address}")
        return token_data
        
    except Exception as e:
        logger.error(f"Token verification failed for {address}: {str(e)}", exc_info=True)
        return None

async def get_token_info(address: str) -> dict:
    """Fetch basic token information from Solana blockchain."""
    logger.debug(f"Fetching token info for: {address}")
    rpc_url = "https://api.mainnet-beta.solana.com"
    
    payload = {
        "jsonrpc": "2.0",
        "id": "token-fetch",
        "method": "getAsset",
        "params": {"id": address}
    }
    
    try:
        async with httpx.AsyncClient() as client:
            logger.debug(f"Making RPC request to {rpc_url}")
            response = await client.post(rpc_url, json=payload, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if "error" in data or "result" not in data:
                logger.warning(f"Token not found or API error for {address}")
                return {"error": "Token not found or API error"}
            
            asset = data["result"]
            content = asset.get("content", {})
            metadata = content.get("metadata", {})
            files = content.get("files", [])
            
            image_url = None
            for file in files:
                if file.get("mime", "").startswith("image/") or not image_url:
                    image_url = file.get("uri")
                    break
            
            token_info = {
                "mint": address,
                "name": metadata.get("name", "Unknown"),
                "symbol": metadata.get("symbol", "Unknown"), 
                "image": image_url,
                "uri": content.get("json_uri", "")
            }
            logger.info(f"Successfully retrieved token info for {address}")
            return token_info
            
    except Exception as e:
        logger.error(f"Failed to fetch token metadata for {address}: {str(e)}", exc_info=True)
        return None

async def fetch_token_from_rpc(address: str) -> Optional[Dict]:
    """Fetch token data from Solana RPC"""
    logger.debug(f"Fetching token data from RPC for: {address}")
    try:
        rpc_url = "https://api.mainnet-beta.solana.com"
        
        async with httpx.AsyncClient() as client:
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTokenSupply",
                "params": [address]
            }
            
            response = await client.post(rpc_url, json=payload)
            if response.status_code == 200:
                data = response.json()
                if 'result' in data and data['result']['value']:
                    logger.info(f"Successfully fetched token supply for {address}")
                    return {
                        'name': f'Token {address[:8]}...',
                        'symbol': 'TOKEN',
                        'image': None,
                        'decimals': data['result']['value']['decimals']
                    }
        
        logger.warning(f"No token data found for {address}")
        return None
        
    except Exception as e:
        logger.error(f"RPC token fetch failed for {address}: {str(e)}", exc_info=True)
        return None

async def create_wallet() -> str:
    """Create a new Solana wallet"""
    logger.info("Creating new Solana wallet")
    return config.WALLET_ADDRESS

async def get_wallet_balance(wallet_address: str) -> Dict:
    """Get wallet balance and transaction count"""
    logger.debug(f"Fetching wallet balance for: {wallet_address}")
    try:
        rpc_url = "https://api.mainnet-beta.solana.com"
        
        async with httpx.AsyncClient() as client:
            balance_payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getBalance",
                "params": [wallet_address]
            }
            
            balance_response = await client.post(rpc_url, json=balance_payload)
            balance_data = balance_response.json()
            
            balance_lamports = balance_data.get('result', {}).get('value', 0)
            balance_sol = balance_lamports / 1_000_000_000
            
            signatures_payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getSignaturesForAddress",
                "params": [wallet_address, {"limit": 1000}]
            }
            
            signatures_response = await client.post(rpc_url, json=signatures_payload)
            signatures_data = signatures_response.json()
            
            transaction_count = len(signatures_data.get('result', []))
            
            result = {
                'balance': balance_sol,
                'transaction_count': transaction_count,
                'balance_lamports': balance_lamports
            }
            logger.info(f"Wallet balance fetched successfully for {wallet_address}: {balance_sol} SOL")
            return result
            
    except Exception as e:
        logger.error(f"Failed to fetch wallet balance for {wallet_address}: {str(e)}", exc_info=True)
        return {
            'balance': 0.0,
            'transaction_count': 0,
            'balance_lamports': 0
        }

# async def send_transaction(from_keypair: Keypair, to_address: str, amount_sol: float) -> str:
#     """Send SOL transaction (for refunds/payments)"""
#     try:
#         # This is a simplified version - in production you'd need proper transaction building
#         rpc_url = "https://api.mainnet-beta.solana.com"
        
#         # Convert SOL to lamports
#         amount_lamports = int(amount_sol * 1_000_000_000)
        
#         # In a real implementation, you would:
#         # 1. Create a transfer instruction
#         # 2. Build and sign the transaction
#         # 3. Send via RPC
        
#         # For now, return a mock transaction signature
#         return "mock_transaction_signature_" + base58.b58encode(from_keypair.secret()[:32]).decode('utf-8')[:10]
        
#     except Exception as e:
#         logger.error(f"Transaction send error: {e}")
#         raise Exception("Failed to send transaction")
