import os

from fastapi.testclient import TestClient

import backend.api as api


def _set_required_env():
    os.environ["COINGECKO_API_KEY"] = "test-key"
    os.environ["AGENTKIT_PRIVATE_KEY"] = "0x" + "1" * 64
    os.environ["BASE_SEPOLIA_RPC_URL"] = "https://sepolia.base.org"
    os.environ["SESSION_SPENDING_CAP_USD"] = "1000"
    os.environ["ADMIN_API_KEY"] = "admin"
    os.environ["DRY_RUN"] = "true"


def test_integration_grow_eth(monkeypatch):
    _set_required_env()

    # Mock balances to avoid real RPC calls
    monkeypatch.setattr(api, "WalletTool", lambda: type("W", (), {"get_balance": lambda self: {"ETH": 0.01, "USDC": 100.0}})())

    # Avoid running real logic in think_and_act
    monkeypatch.setattr(api, "think_and_act", lambda goal: api.THOUGHT_LOG.append(f"Thought: received {goal}"))

    client = TestClient(api.app)

    status = client.get("/api/status", headers={"X-API-KEY": "admin"})
    assert status.status_code == 200
    assert status.json()["balances"]["ETH"] == 0.01

    cmd = client.post(
        "/api/agent/command",
        headers={"X-API-KEY": "admin"},
        json={"goal": "grow ETH"},
    )
    assert cmd.status_code == 200

    status2 = client.get("/api/status", headers={"X-API-KEY": "admin"})
    assert status2.status_code == 200
    assert any("grow ETH" in entry for entry in status2.json()["thought_log"])
