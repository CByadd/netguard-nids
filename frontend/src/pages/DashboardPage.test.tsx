import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import type { DashboardSummary } from "../types/api";
import { DashboardPage } from "./DashboardPage";

vi.mock("../services/api", () => ({
  api: {
    getDashboardSummary: vi.fn(),
    listScenarios: vi.fn().mockResolvedValue([]),
    runScenario: vi.fn(),
  },
}));

vi.mock("../hooks/useWebSocket", () => ({
  useWebSocket: () => ({ lastEvent: null, connected: false }),
}));

const { api } = await import("../services/api");

const SUMMARY: DashboardSummary = {
  active_devices: 4,
  open_incidents: 2,
  critical_incidents: 1,
  total_flows: 120,
  recent_detections: [
    {
      id: 1,
      timestamp: "2026-01-01T00:00:00Z",
      source_ip: "10.0.0.1",
      destination_ip: "10.0.0.2",
      detection_type: "reconnaissance",
      detection_method: "rule",
      confidence: 0.9,
      severity: "high",
      anomaly_score: null,
      status: "new",
      evidence: ["evidence line"],
    },
  ],
  threat_distribution: [{ attack_type: "reconnaissance", count: 3 }],
};

describe("DashboardPage", () => {
  it("renders summary stats once loaded", async () => {
    vi.mocked(api.getDashboardSummary).mockResolvedValue(SUMMARY);

    render(<MemoryRouter><DashboardPage /></MemoryRouter>);

    expect(screen.getByText("Loading dashboard…")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText("4")).toBeInTheDocument());
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByText("120")).toBeInTheDocument();
    expect(screen.getByText("reconnaissance")).toBeInTheDocument();
  });

  it("shows an error message when the request fails", async () => {
    vi.mocked(api.getDashboardSummary).mockRejectedValue(new Error("network down"));

    render(<MemoryRouter><DashboardPage /></MemoryRouter>);

    await waitFor(() =>
      expect(screen.getByText(/Failed to load dashboard/)).toBeInTheDocument(),
    );
  });
});
