import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import type { Incident } from "../types/api";
import { IncidentsPage } from "./IncidentsPage";

vi.mock("../services/api", () => ({
  api: { listIncidents: vi.fn() },
}));

const { api } = await import("../services/api");

const INCIDENT: Incident = {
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
};

describe("IncidentsPage", () => {
  it("lists incidents and re-fetches when the status filter changes", async () => {
    vi.mocked(api.listIncidents).mockResolvedValue([INCIDENT]);

    render(
      <MemoryRouter>
        <IncidentsPage />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("INC-00001")).toBeInTheDocument());
    expect(api.listIncidents).toHaveBeenCalledWith({ status: undefined, limit: 200 });

    await userEvent.selectOptions(screen.getByRole("combobox"), "investigating");

    await waitFor(() =>
      expect(api.listIncidents).toHaveBeenCalledWith({ status: "investigating", limit: 200 }),
    );
  });

  it("shows an empty state when there are no incidents", async () => {
    vi.mocked(api.listIncidents).mockResolvedValue([]);

    render(
      <MemoryRouter>
        <IncidentsPage />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText(/No incidents recorded yet/)).toBeInTheDocument());
  });
});
