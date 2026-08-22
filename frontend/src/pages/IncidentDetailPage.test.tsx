import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import type { IncidentDetail } from "../types/api";
import { IncidentDetailPage } from "./IncidentDetailPage";

vi.mock("../services/api", () => ({
  api: { getIncident: vi.fn(), updateIncidentStatus: vi.fn() },
}));

const { api } = await import("../services/api");

const DETAIL: IncidentDetail = {
  id: 1,
  incident_number: "INC-00001",
  title: "Potential Port Scanning Activity",
  attack_type: "reconnaissance",
  source: "10.0.0.1",
  target: "10.0.0.2",
  severity: "high",
  confidence: 0.94,
  risk_score: 78,
  status: "new",
  first_seen: "2026-01-01T00:00:00Z",
  last_seen: "2026-01-01T00:00:00Z",
  created_at: "2026-01-01T00:00:03Z",
  updated_at: "2026-01-01T00:00:03Z",
  evidence: [
    { id: 1, evidence_type: "rule", description: "43 unique ports contacted", weight: 1, created_at: "2026-01-01T00:00:00Z" },
  ],
  timeline: [{ timestamp: "2026-01-01T00:00:00Z", description: "First activity observed" }],
  detection_methods: ["rule"],
};

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/incidents/1"]}>
      <Routes>
        <Route path="/incidents/:id" element={<IncidentDetailPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("IncidentDetailPage", () => {
  it("renders evidence and timeline from the loaded incident", async () => {
    vi.mocked(api.getIncident).mockResolvedValue(DETAIL);

    renderPage();

    await waitFor(() => expect(screen.getByText("Incident INC-00001")).toBeInTheDocument());
    expect(screen.getByText("43 unique ports contacted")).toBeInTheDocument();
    expect(screen.getByText("First activity observed")).toBeInTheDocument();
  });

  it("applies a valid status change", async () => {
    vi.mocked(api.getIncident).mockResolvedValue(DETAIL);
    vi.mocked(api.updateIncidentStatus).mockResolvedValue({ ...DETAIL, status: "investigating" });

    renderPage();
    await waitFor(() => expect(screen.getByText("Incident INC-00001")).toBeInTheDocument());

    await userEvent.selectOptions(screen.getByRole("combobox"), "investigating");

    await waitFor(() =>
      expect(api.updateIncidentStatus).toHaveBeenCalledWith(1, "investigating"),
    );
  });

  it("shows an inline error on an invalid (409) transition instead of crashing", async () => {
    vi.mocked(api.getIncident).mockResolvedValue(DETAIL);
    vi.mocked(api.updateIncidentStatus).mockRejectedValue(new Error("409 Conflict: bad transition"));

    renderPage();
    await waitFor(() => expect(screen.getByText("Incident INC-00001")).toBeInTheDocument());

    await userEvent.selectOptions(screen.getByRole("combobox"), "resolved");

    await waitFor(() =>
      expect(screen.getByText(/isn't allowed from the current status/)).toBeInTheDocument(),
    );
  });
});
