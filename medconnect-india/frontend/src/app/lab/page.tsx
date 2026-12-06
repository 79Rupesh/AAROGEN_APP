"use client";

import { useState } from "react";
import Link from "next/link";
import { FlaskConical } from "lucide-react";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { useAuth } from "@/lib/auth-context";

const workspaces: Record<string, string> = {
  PHLEBOTOMIST: "/dashboard/collection", LAB_ADMIN: "/dashboard/lab-admin", RECEPTIONIST: "/dashboard/receptionist",
  TECHNICIAN: "/dashboard/technician", PATHOLOGIST: "/dashboard/pathologist",
};

export default function LaboratoryDashboard() {
  const { user, retrySession } = useAuth();
  const [checked, setChecked] = useState(false);
  const lab = user?.memberships.find((member) => member.is_active);
  return <ProtectedRoute>
    <section className="mx-auto my-10 max-w-2xl rounded-3xl border border-slate-200 bg-white p-8 shadow-sm">
      <FlaskConical className="mb-4 h-9 w-9 text-teal-700" />
      <h1 className="text-3xl font-semibold text-slate-900">{lab?.laboratory_name ?? "Laboratory access"}</h1>
      {lab ? <>
        <p className="my-4 text-slate-600">Your assigned role is {lab.role.toLowerCase().replaceAll("_", " ")}.</p>
        <Link className="inline-block rounded-xl bg-teal-700 px-5 py-3 text-white" href={workspaces[lab.role]}>Open my workspace</Link>
      </> : <>
        <p className="my-4 text-slate-600">Ask your laboratory administrator to add {user?.email} to the staff list and assign your role.</p>
        <button className="rounded-xl bg-teal-700 px-5 py-3 text-white" onClick={async () => { await retrySession(); setChecked(true); }}>Check membership</button>
        {checked && <p role="status" className="mt-3 text-sm">No active laboratory membership was found.</p>}
      </>}
    </section>
  </ProtectedRoute>;
}
