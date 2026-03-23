from __future__ import annotations

from dataclasses import asdict

from config.env_loader import get_env
from tools.price_tool import get_price
from tools.swap_tool import swap_eth_to_usdc
from tools.wallet_tool import WalletTool

ETH_LOW_BALANCE_THRESHOLD = 0.05  # ETH


def _log(label: str, message: str) -> None:
    print(f"{label}: {message}")


def think_and_act(user_goal: str) -> None:
    """
    ReAct-style loop (lightweight, no LLM yet).
    Logs Thought/Action/Observation and performs only read-only or
    intent construction actions.
    """
    _ = get_env()

    wallet = WalletTool()
    wallet_state = wallet.get_balance()
    _log("Thought", "I should check the wallet status and ETH price.")

    _log("Action", "get_wallet_state")
    _log("Observation", str(wallet_state))

    _log("Action", "get_price(ETH)")
    eth_price = get_price("ethereum")
    _log("Observation", f"ETH price (USD): {eth_price}")

    eth_balance = float(wallet_state.get("ETH", 0.0))

    # Heuristic: if low ETH and goal mentions grow, plan a swap intent.
    if eth_balance < ETH_LOW_BALANCE_THRESHOLD and "grow" in user_goal.lower():
        _log(
            "Thought",
            "ETH balance is low and goal is to grow; plan a swap from USDC -> ETH.",
        )
        _log("Action", "plan_swap_usdc_to_eth")
        _log(
            "Observation",
            "Swap planning placeholder. Implement USDC->ETH swap via AgentKit/CDP.",
        )
    elif "swap" in user_goal.lower():
        _log("Thought", "User requested a swap; preparing ETH -> USDC intent.")
        _log("Action", "swap_eth_to_usdc")
        intent = swap_eth_to_usdc(0.01, dry_run=True)
        _log("Observation", str(asdict(intent)))
    else:
        _log("Thought", "No actionable trade condition met; standing by.")
        _log("Action", "noop")
        _log("Observation", "No action taken.")


if __name__ == "__main__":
    print("Autonomous Treasury ReAct Agent (scaffold)")
    while True:
        try:
            goal = input("Goal: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not goal:
            continue

        try:
            think_and_act(goal)
        except Exception as exc:  # keep CLI resilient during scaffolding
            print(f"Error: {exc}")
