"""
Solana Trading Framework
Clean, educational framework for Jupiter DEX integration.
"""

from solana_trader.jupiter import JupiterAPI, JupiterAPIError, QuoteResponse, PriceResponse

__version__ = "1.0.0"
__all__ = [
    "JupiterAPI",
    "JupiterAPIError", 
    "QuoteResponse",
    "PriceResponse",
]
