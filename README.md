# Solana Trading Framework

A clean, educational Python framework for interacting with Solana's Jupiter DEX Aggregator API.

**Status:** Active | **Python:** 3.10+

## Overview

This framework provides:
- Jupiter v6 API integration for price quotes and swap transactions
- Solana RPC connection management
- Configuration system with environment variables
- Comprehensive error handling and retry logic

**Note:** This is the public framework layer. Trading strategies, risk management, and execution logic are proprietary and maintained separately.

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### Get SOL Price

```python
from solana_trader import JupiterAPI

with JupiterAPI() as api:
    price = api.get_price("So11111111111111111111111111111111111111112")
    print(f"SOL Price: ${price.value}")
```

### Get Swap Quote

```python
from solana_trader import JupiterAPI

with JupiterAPI() as api:
    quote = api.get_quote(
        input_mint="So11111111111111111111111111111111111111112",
        output_mint="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
        amount=1_000_000_000,
    )
    print(f"Quote: {quote.in_amount} -> {quote.out_amount}")
```

### Get Multiple Prices

```python
from solana_trader import JupiterAPI

with JupiterAPI() as api:
    prices = api.get_multiple_prices([
        "So11111111111111111111111111111111111111112",  # SOL
        "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC
    ])
    for p in prices:
        if p:
            print(f"{p.id}: ${p.price}")
```

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `JUPITER_API_KEY` | Jupiter API key | - |
| `SOLANA_RPC_URL` | Solana RPC endpoint | Devnet |
| `API_TIMEOUT` | Request timeout (s) | 10 |
| `MAX_RETRIES` | Retry attempts | 3 |

## API Reference

### `JupiterAPI`

| Method | Description |
|--------|-------------|
| `get_quote()` | Get swap quote |
| `get_price()` | Get single token price |
| `get_multiple_prices()` | Get multiple token prices |
| `get_swap_transaction()` | Get serialized transaction |

## Jupiter Token Mints

- **SOL**: `So11111111111111111111111111111111111111112`
- **USDC**: `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`

## License

Educational framework only.
