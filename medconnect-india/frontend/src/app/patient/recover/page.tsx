import Link from "next/link";
import { KeyRound } from "lucide-react";
import { PatientIdRecoveryForm } from "@/components/PatientIdRecoveryForm";

export default function PatientRecoverPage() {
  return (
    <div className="mx-auto my-12 max-w-md space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xl sm:p-8">
      <div>
        <KeyRound className="mb-3 h-7 w-7 text-[#0756B8]" />
        <h1 className="text-2xl font-bold text-slate-900">Recover Permanent Patient ID</h1>
        <p className="mt-1 text-sm text-slate-600">Use the mobile number registered with your laboratory.</p>
      </div>
      <PatientIdRecoveryForm>
        <div className="flex flex-wrap gap-4 text-[#0756B8]">
          <Link href="/patient">Proceed to Patient Portal</Link>
          <Link href="/login">Sign In to Account</Link>
        </div>
      </PatientIdRecoveryForm>
      <p className="border-t pt-4 text-sm text-slate-600">Lost access to your mobile number? Contact your laboratory for assisted recovery.</p>
    </div>
  );
}
