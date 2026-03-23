from __future__ import annotations

from typing import List

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from config.env_loader import get_env
from main import think_and_act
from tools.swap_tool import swap_eth_to_usdc
from tools.wallet_tool import WalletTool

app = FastAPI(title="Autonomous Treasury API")

THOUGHT_LOG: List[str] = []


class AgentCommand(BaseModel):
    goal: str


class SwapRequest(BaseModel):
    amount_eth: float


def _require_api_key(x_api_key: str | None) -> None:
    env = get_env()
    admin_key = env["ADMIN_API_KEY"]
    if not x_api_key or x_api_key != admin_key:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/api/status")
def get_status(x_api_key: str | None = Header(default=None, alias="X-API-KEY")):
    _require_api_key(x_api_key)
    wallet = WalletTool()
    balances = wallet.get_balance()
    return {
        "balances": balances,
        "thought_log": THOUGHT_LOG[-100:],
    }


@app.post("/api/agent/command")
def agent_command(payload: AgentCommand, x_api_key: str | None = Header(default=None, alias="X-API-KEY")):
    _require_api_key(x_api_key)
    THOUGHT_LOG.append(f"Goal received: {payload.goal}")
    think_and_act(payload.goal)
    return {"ok": True}


@app.post("/api/agent/swap")
def agent_swap(payload: SwapRequest, x_api_key: str | None = Header(default=None, alias="X-API-KEY")):
    _require_api_key(x_api_key)
    result = swap_eth_to_usdc(payload.amount_eth, dry_run=True)
    THOUGHT_LOG.append(f"Swap intent: {payload.amount_eth} ETH -> USDC (dry_run)")
    return {"ok": True, "result": result}
