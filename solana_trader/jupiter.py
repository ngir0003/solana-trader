"""
Jupiter API Client
Handles all interactions with Jupiter Aggregator API for Solana trading.
"""

import requests
import time
import re
import json
from typing import Optional, Dict, Any
from dataclasses import dataclass
from urllib.parse import urljoin


@dataclass
class QuoteResponse:
    """Response from Jupiter quote API"""
    in_amount: int
    out_amount: int
    other_amount_threshold: int
    slippage_bps: int
    price_impact: float
    platform_fee: int
    fee_amount: int
    context_slot: int
    time_taken_ms: int
    swap_mode: str
    serialized_transaction: str
    fee_account: str
    token_amounts: list
    route_plan: list
    fee_breakdown: dict


@dataclass
class PriceResponse:
    """Response from Jupiter price API"""
    id: str
    value: float
    decimals: int
    updated_at: str
    # Additional fields that might be present
    symbol: Optional[str] = None
    name: Optional[str] = None


class JupiterAPIError(Exception):
    """Base exception for Jupiter API errors"""
    pass


class JupiterAPI:
    """Client for Jupiter Aggregator API"""

    BASE_URL = "https://quote-api.jup.ag/v6"
    PRICE_URL = "https://price.jup.ag/price"

    def __init__(self, timeout: int = 10, max_retries: int = 3):
        """
        Initialize Jupiter API client

        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request with retry logic

        Args:
            method: HTTP method (GET, POST)
            endpoint: API endpoint path
            params: Query parameters
            json_data: JSON body for POST requests

        Returns:
            Response JSON data

        Raises:
            JupiterAPIError: If request fails after retries
        """
        url = urljoin(self.BASE_URL, endpoint)
        last_error = None

        for attempt in range(self.max_retries):
            try:
                if method.upper() == "GET":
                    response = self.session.get(
                        url,
                        params=params,
                        timeout=self.timeout
                    )
                elif method.upper() == "POST":
                    response = self.session.post(
                        url,
                        json=json_data,
                        timeout=self.timeout
                    )
                else:
                    raise ValueError(f"Unsupported method: {method}")

                response.raise_for_status()
                try:
                    return response.json()
                except json.JSONDecodeError as json_err:
                    last_error = json_err
                    if attempt < self.max_retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff
                        time.sleep(wait_time)
                        continue

            except requests.exceptions.RequestException as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    time.sleep(wait_time)
                    continue

        raise JupiterAPIError(f"Request failed after {self.max_retries} attempts: {last_error}")

    def _to_snake_case(self, data: dict) -> dict:
        """Convert camelCase keys from Jupiter API to snake_case for dataclasses.

        Only keeps keys that map to fields in the target dataclass to avoid
        passing unexpected arguments.
        """
        # QuoteResponse fields (snake_case)
        allowed = {
            "in_amount", "out_amount", "other_amount_threshold",
            "slippage_bps", "price_impact", "platform_fee",
            "fee_amount", "context_slot", "time_taken_ms",
            "swap_mode", "serialized_transaction", "fee_account",
            "token_amounts", "route_plan", "fee_breakdown",
        }
        result = {}
        for key, value in data.items():
            # Explicit alias for Jupiter's 'timeTaken' field
            snake_key = "time_taken_ms" if key == "timeTaken" else re.sub(r'(?<!^)(?=[A-Z])', '_', key).lower()
            if snake_key in allowed:
                result[snake_key] = value
        return result

    def get_quote(
        self,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 50,
        only_direct_routes: bool = False,
        as_legacy_transaction: bool = False,
        auto_slippage: bool = False
    ) -> QuoteResponse:
        """
        Get a quote for swapping tokens

        Args:
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount of input tokens (in smallest units)
            slippage_bps: Slippage tolerance in basis points (default: 50 = 0.5%)
            only_direct_routes: Only return direct routes
            as_legacy_transaction: Return legacy transaction format
            auto_slippage: Let Jupiter determine optimal slippage

        Returns:
            QuoteResponse object with swap details

        Raises:
            JupiterAPIError: If quote request fails
        """
        params = {
            "inputMint": input_mint,
            "outputMint": output_mint,
            "amount": amount,
            "slippageBps": slippage_bps,
            "onlyDirectRoutes": only_direct_routes,
            "asLegacyTransaction": as_legacy_transaction,
            "autoSlippage": auto_slippage
        }

        data = self._make_request("GET", "/quote", params=params)
        snake_data = self._to_snake_case(data)

        # Convert string numeric values to proper types
        numeric_fields = {"in_amount", "out_amount", "other_amount_threshold",
                          "slippage_bps", "platform_fee", "fee_amount", "context_slot"}
        for field in numeric_fields:
            if field in snake_data and snake_data[field] is not None:
                snake_data[field] = int(snake_data[field])
        if "price_impact" in snake_data and snake_data["price_impact"] is not None:
            snake_data["price_impact"] = float(snake_data["price_impact"])
        if "time_taken_ms" in snake_data and snake_data["time_taken_ms"] is not None:
            snake_data["time_taken_ms"] = int(snake_data["time_taken_ms"])

        return QuoteResponse(**snake_data)

    def get_price(self, mint: str) -> PriceResponse:
        """
        Get current price for a token

        Args:
            mint: Token mint address

        Returns:
            PriceResponse object with price information

        Raises:
            JupiterAPIError: If price request fails
        """
        params = {"tokens": mint}
        data = self._make_request("GET", self.PRICE_URL, params=params)

        # Jupiter price API returns: {"data": {"mint": {"price": X, ...}}}
        # data is a flat dict keyed by mint address
        if "data" not in data or not isinstance(data["data"], dict):
            raise JupiterAPIError(f"Invalid price response format: expected {{'data': {{mint: ...}}}}")

        price_data = data["data"].get(mint)
        if price_data is None:
            raise JupiterAPIError(f"No price data available for mint: {mint}")

        if "price" not in price_data:
            raise JupiterAPIError(f"No 'price' field in response for mint: {mint}")

        return PriceResponse(
            id=price_data.get("id", mint),
            value=float(price_data["price"]),
            decimals=int(price_data.get("decimals", 9)),
            updated_at=str(price_data.get("timestamp", "")),
            symbol=price_data.get("symbol"),
            name=price_data.get("name"),
        )

    def get_multiple_prices(self, mints: list) -> list:
        """
        Get prices for multiple tokens

        Args:
            mints: List of token mint addresses

        Returns:
            List of PriceResponse objects

        Raises:
            JupiterAPIError: If price request fails
        """
        params = {"tokens": ",".join(mints)}
        data = self._make_request("GET", self.PRICE_URL, params=params)

        # Jupiter price API returns: {"data": {mint: {"price": X, ...}}}
        if "data" not in data or not isinstance(data["data"], dict):
            raise JupiterAPIError(f"Invalid price response format")

        results = []
        for mint in mints:
            mint_data = data["data"].get(mint)
            if mint_data and "price" in mint_data:
                results.append(PriceResponse(
                    id=mint_data.get("id", mint),
                    value=float(mint_data["price"]),
                    decimals=int(mint_data.get("decimals", 9)),
                    updated_at=str(mint_data.get("timestamp", "")),
                    symbol=mint_data.get("symbol"),
                    name=mint_data.get("name"),
                ))
            else:
                results.append(None)
        return results

    def get_swap_transaction(
        self,
        quote_response: QuoteResponse,
        wallet_address: str,
        priority_fee_micro_lamports: int = 100_000,
        wrap_and_unwrap_sol: bool = True
    ) -> Dict[str, Any]:
        """
        Get serialized swap transaction

        Args:
            quote_response: QuoteResponse object from get_quote
            wallet_address: Wallet address to send transaction to
            priority_fee_micro_lamports: Priority fee in micro-lamports (default: 100000)
            wrap_and_unwrap_sol: Automatically wrap/unwrap SOL (default: True)

        Returns:
            Dictionary with serialized transaction

        Raises:
            JupiterAPIError: If swap transaction request fails
        """
        endpoint = "/swap"
        json_data = {
            "quoteResponse": quote_response.__dict__,
            "userPublicKey": wallet_address,
            "wrapAndUnwrapSol": wrap_and_unwrap_sol,
            "priorityFee": {
                "priorityLevel": "high",
                "computeUnitPriceMicroLamps": priority_fee_micro_lamports
            }
        }

        data = self._make_request("POST", endpoint, json_data=json_data)
        return data

    def close(self):
        """Close the session"""
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
