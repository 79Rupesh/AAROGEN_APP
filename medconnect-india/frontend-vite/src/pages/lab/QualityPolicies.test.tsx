import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { QualityPolicies } from "./QualityPolicies";

const mockApiFetch = vi.fn();

vi.mock("@/lib/api/client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api/client")>("@/lib/api/client");
  return {
    ...actual,
    apiFetch: (...args: unknown[]) => mockApiFetch(...args),
  };
});

describe("QualityPolicies (Configurable QC Policy Management)", () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it("renders pre-SOP boundary banner, policy lifecycle stages, bindings, and decisions", async () => {
    mockApiFetch
      .mockResolvedValueOnce([
        {
          id: "pol-1",
          site: "site-1111-2222",
          serial: "TEST-ONLY-01",
          code: "CBC",
          stage: "ACTIVE",
          spec: {
            sop: "TEST ONLY SOP",
            version: "v1.0",
            levels: ["NORMAL", "HIGH"],
            frequency_minutes: 30,
            validity_minutes: 60,
            warning: "HOLD",
            failure: "REPEAT_CONTROLS",
          },
          author: "u1",
          approver: "u2",
          activated: "2026-12-10T00:00:00Z",
        },
      ])
      .mockResolvedValueOnce([{ lab: "lab-1", site: "site-1111-2222", serial: "TEST-ONLY-01" }])
      .mockResolvedValueOnce([
        {
          id: "dec-1",
          site: "site-1111-2222",
          result: "res-1",
          policy: "pol-1",
          report: "rep-1",
          at: "2026-12-10T01:00:00Z",
          outcome: "ACCEPTED",
        },
      ]);

    render(<QualityPolicies lab="lab-1" />);

    expect(screen.getByText(/No default clinical QC thresholds/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/TEST ONLY SOP · v1\.0/)).toBeInTheDocument();
    });
    expect(screen.getByText("ACTIVE")).toBeInTheDocument();
    expect(screen.getByText("TEST-ONLY-01")).toBeInTheDocument();
    expect(screen.getAllByText("ACCEPTED")).toHaveLength(2);
  });
});
