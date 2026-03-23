import { useEffect, useMemo, useState } from "react";

const STATUS_POLL_MS = 5000;
const API_KEY = import.meta.env.VITE_API_KEY || "";

export default function App() {
  const [goal, setGoal] = useState("");
  const [swapAmount, setSwapAmount] = useState("0.01");
  const [thoughtLog, setThoughtLog] = useState([]);
  const [balances, setBalances] = useState({});
  const [statusError, setStatusError] = useState("");
  const [isExecuting, setIsExecuting] = useState(false);
  const [isSwapping, setIsSwapping] = useState(false);

  const canExecute = useMemo(() => {
    return goal.trim().length > 0 && !isExecuting;
  }, [goal, isExecuting]);

  const canSwap = useMemo(() => {
    const amt = Number(swapAmount);
    return Number.isFinite(amt) && amt > 0 && !isSwapping;
  }, [swapAmount, isSwapping]);

  async function fetchStatus() {
    try {
      setStatusError("");
      const res = await fetch("/api/status", {
        headers: {
          "X-API-KEY": API_KEY,
        },
      });
      if (!res.ok) {
        throw new Error(`status ${res.status}`);
      }
      const data = await res.json();
      setBalances(data?.balances ?? {});
      if (Array.isArray(data?.thought_log)) {
        setThoughtLog(data.thought_log);
      }
    } catch (err) {
      setStatusError("Unable to fetch status.");
    }
  }

  useEffect(() => {
    fetchStatus();
    const id = setInterval(fetchStatus, STATUS_POLL_MS);
    return () => clearInterval(id);
  }, []);

  async function executeGoal() {
    if (!canExecute) return;
    setIsExecuting(true);
    try {
      const res = await fetch("/api/agent/command", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-KEY": API_KEY,
        },
        body: JSON.stringify({ goal }),
      });
      if (!res.ok) {
        throw new Error(`command ${res.status}`);
      }
      await fetchStatus();
    } catch (err) {
      setStatusError("Execution failed.");
    } finally {
      setIsExecuting(false);
    }
  }

  async function executeSwap() {
    if (!canSwap) return;
    setIsSwapping(true);
    try {
      const res = await fetch("/api/agent/swap", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-KEY": API_KEY,
        },
        body: JSON.stringify({ amount_eth: Number(swapAmount) }),
      });
      if (!res.ok) {
        throw new Error(`swap ${res.status}`);
      }
      await fetchStatus();
    } catch (err) {
      setStatusError("Swap failed.");
    } finally {
      setIsSwapping(false);
    }
  }

  return (
    <main className="app">
      <header className="header">
        <h1>Autonomous Treasury Agent</h1>
        <div className="warning">TESTNET ONLY</div>
      </header>

      <section className="card">
        <label className="label" htmlFor="goal-input">
          Agent goal
        </label>
        <div className="row">
          <input
            id="goal-input"
            type="text"
            placeholder="e.g., grow treasury safely"
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
          />
          <button onClick={executeGoal} disabled={!canExecute}>
            Execute
          </button>
        </div>
      </section>

      <section className="card">
        <label className="label" htmlFor="swap-input">
          Swap ETH ? USDC
        </label>
        <div className="row">
          <input
            id="swap-input"
            type="number"
            min="0"
            step="0.001"
            value={swapAmount}
            onChange={(e) => setSwapAmount(e.target.value)}
          />
          <button onClick={executeSwap} disabled={!canSwap}>
            Swap
          </button>
        </div>
      </section>

      <section className="grid">
        <div className="card">
          <h2>Thought Log</h2>
          <div className="log">
            {thoughtLog.length === 0 ? (
              <div className="muted">No thoughts yet.</div>
            ) : (
              thoughtLog.map((t, i) => (
                <div className="log-row" key={`${t}-${i}`}>
                  {t}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="card">
          <h2>Balances</h2>
          <table className="table">
            <thead>
              <tr>
                <th>Asset</th>
                <th>Balance</th>
              </tr>
            </thead>
            <tbody>
              {Object.keys(balances).length === 0 ? (
                <tr>
                  <td colSpan={2} className="muted">
                    No balance data.
                  </td>
                </tr>
              ) : (
                Object.entries(balances).map(([asset, amount]) => (
                  <tr key={asset}>
                    <td>{asset}</td>
                    <td>{amount}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {statusError ? <div className="error">{statusError}</div> : null}
    </main>
  );
}
