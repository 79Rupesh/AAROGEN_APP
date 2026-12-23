import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { PatientPortal } from "@/pages/patient/PatientPortal";
import { PortalShell } from "@/components/layout/PortalShell";
import { DOCTOR_NAV_GROUPS, getDefaultRouteForUser, getLabNavGroups, PATIENT_NAV_GROUPS } from "@/lib/auth/navigation";

const actions = vi.hoisted(() => ({
  login: vi.fn(), register: vi.fn(), clearAuthError: vi.fn(), logout: vi.fn(),
  user: { id: "qa", full_name: "TEST ONLY", is_active: true, email: "qa@example.com",
    is_platform_admin: false, memberships: [] },
  isAuthenticated: false,
}));
vi.mock("@/lib/auth/AuthContext", () => ({ useAuth: () => actions }));
vi.mock("@/pages/patient/PatientDashboardPage", () => ({
  PatientDashboardPage: () => <h1>Test dashboard</h1>,
}));
beforeEach(() => {
  vi.clearAllMocks();
  actions.login.mockResolvedValue({ success: false, error: "Offline" });
  actions.register.mockResolvedValue({ success: false, error: "Offline" });
});

it("selects the admin workspace for a platform-only admin, without a patient identity", () => {
  expect(getDefaultRouteForUser({ ...actions.user, is_platform_admin: true })).toBe("/admin");
  expect(getDefaultRouteForUser({ ...actions.user, is_platform_admin: true, global_patient_id: "TEST" })).toBe("/patient");
});

it("shows sign-off only to roles admitted by the existing verification guard", () => {
  for (const role of ["LAB_ADMIN","BRANCH_ADMIN","RECEPTIONIST","TECHNICIAN","PATHOLOGIST","PHLEBOTOMIST"]) {
    const urls = getLabNavGroups(role).flatMap(group => group.items.map(item => item.href));
    expect(urls.includes("/lab/verification")).toBe(["LAB_ADMIN","PATHOLOGIST"].includes(role));
  }
});

it("shows finance only to authorized desk and admin roles", () => {
  for (const role of ["LAB_ADMIN","BRANCH_ADMIN","RECEPTIONIST","TECHNICIAN","PATHOLOGIST","PHLEBOTOMIST"]) {
    const urls = getLabNavGroups(role).flatMap(group => group.items.map(item => item.href));
    expect(urls.includes("/lab/finance")).toBe(["LAB_ADMIN","BRANCH_ADMIN","RECEPTIONIST"].includes(role));
  }
});

it("offers existing billing and scheduled appointment destinations to the appropriate portal", () => {
  const links = (groups: typeof PATIENT_NAV_GROUPS) => groups.flatMap(g => g.items.map(i => i.href));
  expect(links(PATIENT_NAV_GROUPS)).toContain("/patient/billing");
  expect(links(DOCTOR_NAV_GROUPS)).toContain("/doctor/appointments");
  expect(links(PATIENT_NAV_GROUPS)).not.toContain("/doctor/appointments");
});

it("recovers an obsolete patient URL inside the patient portal", async () => {
  render(<MemoryRouter initialEntries={["/patient/obsolete"]}><Routes><Route path="/patient/*" element={<PatientPortal />} /></Routes></MemoryRouter>);
  expect(await screen.findByText("Test dashboard")).toBeVisible();
});

it("focuses the menu and restores the trigger on Escape", () => {
  render(<MemoryRouter><PortalShell portalTitle="TEST ONLY" navGroups={PATIENT_NAV_GROUPS}>Home</PortalShell></MemoryRouter>);
  const trigger = screen.getByRole("button", { name: "Open navigation menu" });
  trigger.focus();
  fireEvent.click(trigger);
  const dialog = screen.getByRole("dialog", { name: "TEST ONLY navigation" });
  const close = within(dialog).getByRole("button", { name: "Close navigation menu" });
  expect(close).toHaveFocus();
  fireEvent.keyDown(close, { key: "Tab", shiftKey: true });
  expect(within(dialog).getAllByRole("link").at(-1)).toHaveFocus();
  fireEvent.keyDown(dialog, { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(trigger).toHaveFocus();
});

it.each(["login", "register"] as const)("rejects malformed %s before requesting a session", async (mode) => {
  const login = mode === "login";
  render(<MemoryRouter>{login ? <LoginPage /> : <RegisterPage />}</MemoryRouter>);
  if (!login) fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "Test User" } });
  const email = screen.getByLabelText(/Email Address/i);
  fireEvent.change(email, { target: { value: "bad-address" } });
  fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "OnlySynthetic001" } });
  await act(async () => { fireEvent.submit(email.closest("form")!); });
  expect(actions[mode]).not.toHaveBeenCalled();
  expect(screen.getByRole("alert")).toHaveTextContent(/email/i);
});

it.each(["login", "register"] as const)("coalesces repeated %s submit and allows retry after failure", async (mode) => {
  const login = mode === "login";
  render(<MemoryRouter>{login ? <LoginPage /> : <RegisterPage />}</MemoryRouter>);
  if (!login) fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "Test User" } });
  const email = screen.getByLabelText(/Email Address/i);
  fireEvent.change(email, { target: { value: "qa@example.com" } });
  fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "OnlySynthetic001" } });
  const form = email.closest("form")!;
  await act(async () => { fireEvent.submit(form); fireEvent.submit(form); });
  expect(actions[mode]).toHaveBeenCalledTimes(1);
  expect(screen.getByRole("alert")).toHaveTextContent("Offline");
  await act(async () => { fireEvent.submit(form); });
  expect(actions[mode]).toHaveBeenCalledTimes(2);
});
