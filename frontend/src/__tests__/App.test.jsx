import "@testing-library/jest-dom";
import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import App from "../App.jsx";

describe("App", () => {
  it("shows testnet warning and disabled execute when unauthorized", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        balances: { ETH: "0.0", USDC: "0.0" },
        authorized: false,
        thought_log: [],
      })
    }));

    render(<App />);

    expect(screen.getByText("TESTNET ONLY")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Not authorized")).toBeDisabled();
    });
  });
});
