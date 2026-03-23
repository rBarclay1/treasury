import os

import tools.wallet_tool as wallet_tool


class _FakeAgentKitClient:
    def __init__(self, *args, **kwargs):
        pass


class _FakeAccount:
    def __init__(self, address):
        self.address = address


class _FakeAccountManager:
    def from_key(self, _private_key):
        return _FakeAccount("0xabc")


class _FakeEth:
    chain_id = 84532

    def __init__(self):
        self.account = _FakeAccountManager()

    def get_balance(self, _address):
        return 2 * 10**18


class _FakeWeb3:
    class HTTPProvider:
        def __init__(self, _url):
            pass

    def __init__(self, _provider):
        self.eth = _FakeEth()

    def is_connected(self):
        return True

    def from_wei(self, value, _unit):
        return value / 10**18


def _set_required_env():
    os.environ["COINGECKO_API_KEY"] = "test-key"
    os.environ["AGENTKIT_PRIVATE_KEY"] = "0x" + "1" * 64
    os.environ["BASE_SEPOLIA_RPC_URL"] = "https://sepolia.base.org"
    os.environ["SESSION_SPENDING_CAP_USD"] = "1000"
    os.environ["ADMIN_API_KEY"] = "admin"


def test_wallet_tool_get_balance(monkeypatch):
    _set_required_env()
    monkeypatch.setattr(wallet_tool, "Web3", _FakeWeb3)

    class _FakeAgentKit:
        Client = _FakeAgentKitClient

    monkeypatch.setattr(wallet_tool, "coinbase_agentkit", _FakeAgentKit)

    wallet = wallet_tool.WalletTool()
    balances = wallet.get_balance()

    assert wallet.get_address() == "0xabc"
    assert balances["ETH"] == 2.0
    assert "USDC" in balances


def test_wallet_tool_cap_check(monkeypatch):
    _set_required_env()
    monkeypatch.setattr(wallet_tool, "Web3", _FakeWeb3)

    wallet = wallet_tool.WalletTool()
    wallet.session_tracker.cap = 10.0

    wallet.check_cap(5.0)

    try:
        wallet.check_cap(20.0)
        assert False, "expected cap exceeded"
    except Exception as exc:
        assert "cap exceeded" in str(exc)
