from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from web3 import Web3

from config.env_loader import get_env, get_optional

# Optional import of Coinbase AgentKit Python SDK
try:  # pragma: no cover
    import coinbase_agentkit  # noqa: F401
except Exception:  # pragma: no cover
    coinbase_agentkit = None


ERC20_BALANCE_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function",
    },
]


@dataclass
class SessionSpendingTracker:
    spent_this_session: float
    cap: float

    @classmethod
    def from_env(cls) -> "SessionSpendingTracker":
        env = get_env()
        cap_str = env["SESSION_SPENDING_CAP_USD"]
        try:
            cap = float(cap_str)
        except ValueError as exc:
            raise ValueError("SESSION_SPENDING_CAP_USD must be a number") from exc
        return cls(spent_this_session=0.0, cap=cap)

    def can_spend(self, amount_usd: float) -> bool:
        return (self.spent_this_session + amount_usd) <= self.cap

    def record_spend(self, amount_usd: float) -> None:
        self.spent_this_session += amount_usd


class WalletTool:
    """
    Wallet helper for Base Sepolia using Coinbase AgentKit SDK (when available)
    and web3.py for balance reads.
    """

    def __init__(self, private_key: str | None = None, rpc_url: str | None = None) -> None:
        env = get_env()

        self.private_key = private_key or env["AGENTKIT_PRIVATE_KEY"]
        self.rpc_url = rpc_url or env["BASE_SEPOLIA_RPC_URL"]

        self.web3 = Web3(Web3.HTTPProvider(self.rpc_url))
        if not self.web3.is_connected():
            raise ConnectionError("Failed to connect to BASE_SEPOLIA_RPC_URL")

        self._assert_testnet_only(self.web3, self.rpc_url)

        self.account = self.web3.eth.account.from_key(self.private_key)
        self.session_tracker = SessionSpendingTracker.from_env()

        # Initialize AgentKit client if available (optional, not required for reads)
        self.agentkit_client: Any | None = None
        if coinbase_agentkit is not None:
            # Avoid hard-coding API specifics; initialize only if a known entrypoint exists.
            if hasattr(coinbase_agentkit, "Client"):
                self.agentkit_client = coinbase_agentkit.Client(
                    private_key=self.private_key, rpc_url=self.rpc_url
                )
            elif hasattr(coinbase_agentkit, "AgentKit"):
                self.agentkit_client = coinbase_agentkit.AgentKit(
                    private_key=self.private_key, rpc_url=self.rpc_url
                )

    @staticmethod
    def _assert_testnet_only(web3: Web3, rpc_url: str) -> None:
        expected_chain_id = 84532  # Base Sepolia
        chain_id = web3.eth.chain_id
        if chain_id != expected_chain_id:
            raise ValueError(
                f"Unsafe network: expected Base Sepolia (chain_id {expected_chain_id}), got {chain_id}"
            )
        if "sepolia" not in rpc_url.lower():
            raise ValueError("RPC URL does not look like Base Sepolia; refusing to continue")

    def get_address(self) -> str:
        return self.account.address

    def get_native_balance(self) -> float:
        balance_wei = self.web3.eth.get_balance(self.account.address)
        balance_eth = self.web3.from_wei(balance_wei, "ether")
        return float(balance_eth)

    def _get_erc20_balance(self, token_address: str) -> float:
        contract = self.web3.eth.contract(address=token_address, abi=ERC20_BALANCE_ABI)
        raw_balance = contract.functions.balanceOf(self.account.address).call()
        decimals = contract.functions.decimals().call()
        return raw_balance / (10 ** decimals)

    def get_balance(self) -> dict:
        """Return balances for ETH and USDC (USDC optional if address not provided)."""
        eth_balance = self.get_native_balance()
        usdc_address = get_optional("BASE_SEPOLIA_USDC_ADDRESS")
        usdc_balance = 0.0
        if usdc_address:
            usdc_balance = self._get_erc20_balance(usdc_address)

        return {"ETH": eth_balance, "USDC": usdc_balance}

    def check_cap(self, amount_usd: float) -> None:
        """Raise if spending cap would be exceeded by amount_usd."""
        if not self.session_tracker.can_spend(amount_usd):
            raise Exception("cap exceeded")
