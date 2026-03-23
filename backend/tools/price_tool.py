from __future__ import annotations

import time
from functools import lru_cache

import requests

from config.env_loader import get_env

CACHE_TTL_SECONDS = 30


@lru_cache(maxsize=256)
def _cached_price(symbol: str, bucket: int) -> float:
    env = get_env()
    api_key = env["COINGECKO_API_KEY"]

    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": symbol, "vs_currencies": "usd"}
    headers = {"x-cg-pro-api-key": api_key}

    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        price = float(data[symbol]["usd"])
        return price
    except (requests.RequestException, KeyError, ValueError) as exc:
        raise RuntimeError(f"CoinGecko API error for symbol '{symbol}': {exc}") from exc


def get_price(symbol: str) -> float:
    """Fetch current USD price for a symbol using CoinGecko, cached for 30s."""
    if not symbol or not isinstance(symbol, str):
        raise ValueError("symbol must be a non-empty string")
    symbol_id = symbol.strip().lower()
    bucket = int(time.time() // CACHE_TTL_SECONDS)
    return _cached_price(symbol_id, bucket)


def get_quote(from_symbol: str, to_symbol: str, amount: float) -> float:
    """Return the amount of to_symbol for the given from_symbol amount."""
    if amount < 0:
        raise ValueError("amount must be non-negative")

    from_price = get_price(from_symbol)
    to_price = get_price(to_symbol)
    if to_price == 0:
        raise ValueError("to_symbol price is zero")

    usd_value = amount * from_price
    return usd_value / to_price
