import os

import tools.swap_tool as swap_tool


class _FakeTracker:
    def __init__(self, cap):
        self.spent_this_session = 0.0
        self.cap = cap

    def record_spend(self, amount_usd: float) -> None:
        self.spent_this_session += amount_usd


class _FakeWallet:
    def __init__(self, cap=1000.0):
        self.session_tracker = _FakeTracker(cap)

    def get_address(self):
        return "0xabc"

    def check_cap(self, amount_usd: float) -> None:
        if (self.session_tracker.spent_this_session + amount_usd) > self.session_tracker.cap:
            raise Exception("cap exceeded")


def _set_required_env():
    os.environ["COINGECKO_API_KEY"] = "test-key"
    os.environ["AGENTKIT_PRIVATE_KEY"] = "0x" + "1" * 64
    os.environ["BASE_SEPOLIA_RPC_URL"] = "https://sepolia.base.org"
    os.environ["SESSION_SPENDING_CAP_USD"] = "1000"
    os.environ["ADMIN_API_KEY"] = "admin"


def test_swap_cap_enforced(monkeypatch):
    _set_required_env()
    os.environ["DRY_RUN"] = "true"

    monkeypatch.setattr(swap_tool, "get_price", lambda _s: 1000.0)
    monkeypatch.setattr(swap_tool, "WalletTool", lambda: _FakeWallet(cap=50.0))

    try:
        swap_tool.swap_eth_to_usdc(0.1, dry_run=True)
        assert False, "expected cap exceeded"
    except Exception as exc:
        assert "cap exceeded" in str(exc)
