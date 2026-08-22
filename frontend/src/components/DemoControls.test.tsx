import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DemoControls } from "./DemoControls";

vi.mock("../services/api", () => ({
  api: { listScenarios: vi.fn(), runScenario: vi.fn() },
}));

const { api } = await import("../services/api");

describe("DemoControls", () => {
  it("runs a scenario through the real API and reports the result", async () => {
    vi.mocked(api.listScenarios).mockResolvedValue(["port_scan"]);
    vi.mocked(api.runScenario).mockResolvedValue({
      id: 1,
      incident_number: "INC-00001",
      title: "Potential Port Scanning Activity",
      attack_type: "reconnaissance",
      source: "10.0.0.1",
      target: "10.0.0.2",
      severity: "high",
      confidence: 0.9,
      risk_score: 78,
      status: "new",
      first_seen: "2026-01-01T00:00:00Z",
      last_seen: "2026-01-01T00:00:00Z",
    });

    render(<DemoControls />);

    const button = await screen.findByText("Port Scan");
    await userEvent.click(button);

    expect(api.runScenario).toHaveBeenCalledWith("port_scan");
    await waitFor(() => expect(screen.getByText(/INC-00001/)).toBeInTheDocument());
  });

  it("reports when a scenario produces no incident", async () => {
    vi.mocked(api.listScenarios).mockResolvedValue(["normal"]);
    vi.mocked(api.runScenario).mockResolvedValue(null);

    render(<DemoControls />);

    const button = await screen.findByText("Normal Traffic");
    await userEvent.click(button);

    await waitFor(() => expect(screen.getByText(/looked normal/)).toBeInTheDocument());
  });
});
