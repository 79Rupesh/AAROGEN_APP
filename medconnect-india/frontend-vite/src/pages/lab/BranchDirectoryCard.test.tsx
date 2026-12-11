import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { BranchDirectoryCard } from "./BranchDirectoryCard";
import { ApiError } from "@/lib/api/client";

const mockApiFetch = vi.fn();

vi.mock("@/lib/api/client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api/client")>("@/lib/api/client");
  return {
    ...actual,
    apiFetch: (...args: unknown[]) => mockApiFetch(...args),
  };
});

describe("BranchDirectoryCard (BRANCH-003)", () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it("renders branches returned by the sandbox endpoint", async () => {
    mockApiFetch.mockResolvedValueOnce({
      branches: [
        {
          branch_id: "b1",
          code: "BLR-01",
          display_name: "Bengaluru Central",
          status: "ACTIVE",
          site_verified: true,
          revision: 2,
        },
      ],
    });

    render(<BranchDirectoryCard labId="lab-1" mode="all" />);
    await waitFor(() => {
      expect(screen.getByText("Bengaluru Central (BLR-01)")).toBeInTheDocument();
    });
    expect(screen.getByText("ACTIVE")).toBeInTheDocument();
  });

  it("shows isolated sandbox boundary notice when production returns 404", async () => {
    mockApiFetch.mockRejectedValueOnce(new ApiError("Not Found", 404));
    render(<BranchDirectoryCard labId="lab-1" mode="assigned" />);
    await waitFor(() => {
      expect(
        screen.getByText(/Branch management sandbox routes are isolated/i)
      ).toBeInTheDocument();
    });
  });
});
