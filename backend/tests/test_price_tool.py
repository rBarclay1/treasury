import os

import responses

from tools.price_tool import get_price, get_quote


def _set_required_env():
    os.environ["COINGECKO_API_KEY"] = "test-key"
    os.environ["AGENTKIT_PRIVATE_KEY"] = "0x" + "1" * 64
    os.environ["BASE_SEPOLIA_RPC_URL"] = "https://sepolia.base.org"
    os.environ["SESSION_SPENDING_CAP_USD"] = "1000"
    os.environ["ADMIN_API_KEY"] = "admin"


@responses.activate
def test_get_price_cached():
    _set_required_env()
    responses.add(
        responses.GET,
        "https://api.coingecko.com/api/v3/simple/price",
        json={"ethereum": {"usd": 2000}},
        status=200,
    )

    price1 = get_price("ethereum")
    price2 = get_price("ethereum")

    assert price1 == 2000.0
    assert price2 == 2000.0
    assert len(responses.calls) == 1


@responses.activate
def test_get_price_error():
    _set_required_env()
    responses.add(
        responses.GET,
        "https://api.coingecko.com/api/v3/simple/price",
        status=500,
    )

    try:
        get_price("ethereum")
        assert False, "expected error"
    except RuntimeError as exc:
        assert "CoinGecko API error" in str(exc)


@responses.activate
def test_get_quote():
    _set_required_env()
    responses.add(
        responses.GET,
        "https://api.coingecko.com/api/v3/simple/price",
        json={"ethereum": {"usd": 2000}},
        status=200,
    )
    responses.add(
        responses.GET,
        "https://api.coingecko.com/api/v3/simple/price",
        json={"usd-coin": {"usd": 1}},
        status=200,
    )

    quote = get_quote("ethereum", "usd-coin", 0.5)
    assert quote == 1000.0
