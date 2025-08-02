# import logging
# from telegram import Update
# from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters
from utils.config import config
import requests


# logging.basicConfig(
#     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
#     level=logging.INFO
# )

# async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     await context.bot.send_message(chat_id=update.effective_chat.id, text="I'm a bot, please talk to me!")


# async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Message: {update.message.text}")

# if __name__ == '__main__':
#     application = ApplicationBuilder().token(config.TELEGRAM_API).build()
    
#     start_handler = CommandHandler('start', start)
#     echo_handler = MessageHandler(filters.TEXT & (~filters.COMMAND), echo)
#     application.add_handler(start_handler)
#     application.add_handler(echo_handler)

#     application.run_polling()

import requests

TOKEN = config.TELEGRAM_API
URL = "https://e60d3d67bfbe.ngrok-free.app/webhook"

res = requests.get(f"https://api.telegram.org/bot{TOKEN}/setWebhook?url={URL}")
print(res.json())

# import requests

# delete_url = f"https://api.telegram.org/bot{TOKEN}/deleteWebhook"

# res = requests.get(delete_url)
# print(res.json())

# contact_address = "GhWiRxaUUnTgrPusmZsnwYnqmepMBg2BVtSHjnHrbonk"

# import json
# import requests

# def get_token_from_registry(mint_address):
#     url = "https://raw.githubusercontent.com/solana-labs/token-list/main/src/tokens/solana.tokenlist.json"
#     response = requests.get(url)
#     tokens = response.json()["tokens"]

#     for token in tokens:
#         if token["address"] == mint_address:
#             return {
#                 "name": token["name"],
#                 "symbol": token["symbol"]
#             }

#     return {"error": "Not found in registry"}

# # Test it
# print(get_token_from_registry(contact_address))


# import requests

# def get_token_info(mint_address: str) -> dict:
#     """
#     Fetch basic token information from Solana blockchain.
    
#     Args:
#         mint_address (str): The token mint address
        
#     Returns:
#         dict: Token information with name, symbol, image, etc.
#     """
#     rpc_url = "https://api.mainnet-beta.solana.com"
    
#     payload = {
#         "jsonrpc": "2.0",
#         "id": "token-fetch",
#         "method": "getAsset",
#         "params": {"id": mint_address}
#     }
    
#     try:
#         response = requests.post(rpc_url, json=payload, timeout=10)
#         response.raise_for_status()
#         data = response.json()
        
#         if "error" in data or "result" not in data:
#             return {"error": "Token not found or API error"}
        
#         asset = data["result"]
#         content = asset.get("content", {})
#         metadata = content.get("metadata", {})
#         files = content.get("files", [])
        
#         # Get image URL
#         image_url = None
#         for file in files:
#             if file.get("mime", "").startswith("image/") or not image_url:
#                 image_url = file.get("uri")
#                 break
        
#         return {
#             "mint": mint_address,
#             "name": metadata.get("name", "Unknown"),
#             "symbol": metadata.get("symbol", "Unknown"), 
#             "image": image_url,
#             "uri": content.get("json_uri", "")
#         }
        
#     except Exception as e:
#         return {"error": str(e)}

# # Example usage
# if __name__ == "__main__":
#     # Test with your tokens
#     tokens = [
#         "GhWiRxaUUnTgrPusmZsnwYnqmepMBg2BVtSHjnHrbonk",
#         "KTtNxsFzGJBUDCLT5c6k3zKtRacQ2LLzivZ3CdCbonk"
#     ]
    
#     for token in tokens:
#         info = get_token_info(token)
#         print(f"\n{info['name']}, ({info['symbol']})")
#         print(f"Image: {info['image']}")


# import requests
# import json

# # Token contract address
# token_address = "GhWiRxaUUnTgrPusmZsnwYnqmepMBg2BVtSHjnHrbonk"

# def fetch_token_pairs_by_address(token_address):
#     """
#     Fetch all pairs for a specific token address
#     This is the correct endpoint for token addresses
#     """
#     url = f"https://api.dexscreener.com/latest/dex/tokens/{token_address}"
    
#     try:
#         response = requests.get(url)
#         response.raise_for_status()  # Raise an exception for bad status codes
        
#         data = response.json()
#         return data
#     except requests.exceptions.RequestException as e:
#         print(f"Error fetching data: {e}")
#         return None

# def search_token_by_query(query):
#     """
#     Alternative: Search for tokens by name/symbol
#     """
#     url = f"https://api.dexscreener.com/latest/dex/search/?q={query}"
    
#     try:
#         response = requests.get(url)
#         response.raise_for_status()
        
#         data = response.json()
#         return data
#     except requests.exceptions.RequestException as e:
#         print(f"Error searching token: {e}")
#         return None

# def display_token_info(data):
#     """
#     Display formatted token information
#     """
#     if not data or not data.get('pairs'):
#         print("No pairs found for this token")
#         return
    
#     pairs = data['pairs']
#     print(f"Found {len(pairs)} pairs for this token:\n")
    
#     for i, pair in enumerate(pairs, 1):
#         print(f"=== Pair {i} ===")
#         print(f"DEX: {pair.get('dexId', 'N/A')}")
#         print(f"Pair Address: {pair.get('pairAddress', 'N/A')}")
#         print(f"Base Token: {pair.get('baseToken', {}).get('symbol', 'N/A')}")
#         print(f"Quote Token: {pair.get('quoteToken', {}).get('symbol', 'N/A')}")
#         print(f"Price USD: ${pair.get('priceUsd', 'N/A')}")
#         print(f"24h Volume: ${pair.get('volume', {}).get('h24', 'N/A')}")
#         print(f"24h Price Change: {pair.get('priceChange', {}).get('h24', 'N/A')}%")
#         print(f"Liquidity USD: ${pair.get('liquidity', {}).get('usd', 'N/A')}")
#         print(f"URL: {pair.get('url', 'N/A')}")
#         print("-" * 40)

# # Main execution
# if __name__ == "__main__":
#     print("Fetching token data from DexScreener...")
#     print(f"Token Address: {token_address}\n")
    
#     # Method 1: Fetch by token address (recommended)
#     data = fetch_token_pairs_by_address(token_address)
    
#     if data:
#         display_token_info(data)
#     else:
#         print("Failed to fetch data using token address method")
        
#         # Method 2: Try searching (as fallback)
#         print("\nTrying search method as fallback...")
#         search_data = search_token_by_query(token_address)
#         if search_data:
#             display_token_info(search_data)
#         else:
#             print("Search method also failed")

    # Uncomment below to see raw JSON response
    # print("\nRaw JSON Response:")
    # print(json.dumps(data, indent=2))