import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SeverityBadge } from "./SeverityBadge";

describe("SeverityBadge", () => {
  it("renders the human label for each severity", () => {
    render(<SeverityBadge severity="critical" />);
    expect(screen.getByText("Critical")).toBeInTheDocument();
  });

  it("stays legible without color — the label text is always present", () => {
    render(<SeverityBadge severity="low" />);
    expect(screen.getByText("Low")).toBeInTheDocument();
  });
});
