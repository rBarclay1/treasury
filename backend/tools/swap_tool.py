from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from config.env_loader import get_env, get_optional
from tools.price_tool import get_price
from tools.safety import CircuitBreaker
from tools.wallet_tool import WalletTool

# Optional imports to ensure Coinbase AgentKit / CDP SDK are available.
try:  # pragma: no cover
    import coinbase_agentkit
except Exception:  # pragma: no cover
    coinbase_agentkit = None


@dataclass(frozen=True)
class SwapResult:
    dry_run: bool
    tx_hash: str | None
    details: dict


def _parse_bool(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _get_agentkit_client(private_key: str, rpc_url: str) -> Any:
    if coinbase_agentkit is None:
        raise RuntimeError("coinbase-agentkit is not installed")

    if hasattr(coinbase_agentkit, "Client"):
        return coinbase_agentkit.Client(private_key=private_key, rpc_url=rpc_url)
    if hasattr(coinbase_agentkit, "AgentKit"):
        return coinbase_agentkit.AgentKit(private_key=private_key, rpc_url=rpc_url)

    raise RuntimeError("Unsupported coinbase-agentkit client API")


_BREAKER = CircuitBreaker(max_swaps_per_hour=3, max_swaps_per_day=10)


def _normalize_result(result: Any) -> tuple[str | None, dict]:
    tx_hash = None
    details: dict = {}
    if isinstance(result, dict):
        tx_hash = result.get("tx_hash") or result.get("hash")
        details = result
    else:
        tx_hash = getattr(result, "tx_hash", None) or getattr(result, "hash", None)
        details = {"result": result}
    return tx_hash, details


def swap_eth_to_usdc(amount_eth: float, dry_run: bool = False) -> SwapResult:
    """
    Swap ETH -> USDC on Base Sepolia using AgentKit.
    Enforces session cap and circuit breaker. If dry_run=True, no broadcast.
    """
    if amount_eth <= 0:
        raise ValueError("amount_eth must be positive")

    _ = get_env()

    wallet = WalletTool()
    tracker = wallet.session_tracker

    estimated_usd = amount_eth * get_price("ethereum")
    wallet.check_cap(estimated_usd)

    # Force dry-run when env DRY_RUN=true
    if _parse_bool(get_optional("DRY_RUN")):
        dry_run = True

    if not dry_run:
        _BREAKER.check()

    client = _get_agentkit_client(wallet.private_key, wallet.rpc_url)

    try:
        # Build a minimal swap intent. The exact SDK method may differ.
        if hasattr(client, "swap_eth_to_usdc"):
            if dry_run:
                result = client.swap_eth_to_usdc(amount_eth=amount_eth, simulate=True)
            else:
                result = client.swap_eth_to_usdc(amount_eth=amount_eth)
        elif hasattr(client, "swap"):
            if dry_run:
                result = client.swap(
                    from_symbol="ETH",
                    to_symbol="USDC",
                    amount=amount_eth,
                    simulate=True,
                )
            else:
                result = client.swap(
                    from_symbol="ETH",
                    to_symbol="USDC",
                    amount=amount_eth,
                )
        else:
            raise RuntimeError("AgentKit swap API not available")
    except Exception as exc:
        raise RuntimeError(f"Swap execution failed: {exc}") from exc

    if not dry_run:
        tracker.record_spend(estimated_usd)
        _BREAKER.record()

    tx_hash, details = _normalize_result(result)

    return SwapResult(dry_run=dry_run, tx_hash=tx_hash, details=details)
