import React, { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import { amount, appointments, bookingSandbox, branchPath } from "@/lib/api/appointments";
import type { Branch } from "@/lib/api/appointments";
import type {
  DoctorAuthorizedPatient,
  DoctorOrderCatalogItem,
} from "@/lib/api/types";

export function DoctorOrdersPage() {
  const [patients, setPatients] = useState<DoctorAuthorizedPatient[]>([]);
  const [consentId, setConsentId] = useState("");
  const [catalog, setCatalog] = useState<DoctorOrderCatalogItem[]>([]);
  const [selectedCodes, setSelectedCodes] = useState<string[]>([]);
  const [indication, setIndication] = useState("");
  const [search, setSearch] = useState("");
  const [orderMsg, setOrderMsg] = useState<string | null>(null);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [site, setSite] = useState("");
  const [history, setHistory] = useState<{id:string;order_number:string;status:string}[]>([]);
  const branch = branches.find(b => b.site === site);
  const authorizedLab = patients.find(p => p.consent_id === consentId)?.laboratory_id;

  useEffect(() => {
    if (!bookingSandbox || !authorizedLab) return;
    const abort = new AbortController();
    apiFetch<Branch[]>(appointments + "/directory?laboratory_id=" + authorizedLab + "&limit=100",{signal:abort.signal})
      .then(v => {if(!abort.signal.aborted) setBranches(v.filter(b=>b.lab===authorizedLab));})
      .catch(e => {if(!abort.signal.aborted) setError(String(e));});
    return () => abort.abort();
  },[authorizedLab]);
  useEffect(() => {
    const abort = new AbortController();
    if (bookingSandbox && branch && consentId) {
      apiFetch<typeof history>(branchPath(branch.lab,branch.site)+"/doctor-orders/"+consentId,{signal:abort.signal})
        .then(v=>{if(!abort.signal.aborted)setHistory(v);}).catch(e=>{if(!abort.signal.aborted)setError(String(e));});
    }
    return ()=>abort.abort();
  },[branch,consentId,orderMsg]);

  const [loading, setLoading] = useState(true);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<DoctorAuthorizedPatient[]>(endpoints.doctors.patients)
      .then((res) => {
        const eligible = (res ?? []).filter(
          (p) => p.clinical_access && p.scope === "FULL_HISTORY"
        );
        setPatients(eligible);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load patients."))
      .finally(() => setLoading(false));
  }, []);

  const handleSelectConsent = async (id: string) => {
    setConsentId(id);
    setSelectedCodes([]);
    setOrderMsg(null);
    setError(null);
    setSite(""); setBranches([]); setHistory([]);
    if (!id || bookingSandbox) {
      setCatalog([]);
      return;
    }
    setCatalogLoading(true);
    try {
      const items = await apiFetch<DoctorOrderCatalogItem[]>(endpoints.doctors.consentCatalog(id));
      setCatalog(items ?? []);
    } catch (err) {
      setCatalog([]);
      setError(err instanceof Error ? err.message : "Failed to load laboratory test catalog.");
    } finally {
      setCatalogLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!consentId || selectedCodes.length === 0 || !indication.trim()) {
      setError("Select an authorized patient, at least one test, and clinical indication.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setOrderMsg(null);
    try {
      const res = await apiFetch<{ order_number?: string; id?: string }>(
        bookingSandbox && branch ? branchPath(branch.lab,branch.site)+"/doctor-orders" : endpoints.doctors.testOrders,
        {
          method: "POST",
          body: JSON.stringify({
            consent_id: consentId,
            test_codes: selectedCodes,
            indication: indication.trim(),
          }),
        }
      );
      setOrderMsg(
        `Diagnostic order placed${res?.order_number ? ` (Order #${res.order_number})` : ""}.`
      );
      setSelectedCodes([]);
      setIndication("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit diagnostic lab order.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState message="Loading laboratory ordering workspace..." />;

  const filteredCatalog = catalog.filter(
    (c) =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.test_code.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <Card
        title="Laboratory Test Orders"
        subtitle="Order diagnostic tests at the patient's consenting laboratory"
      >
        {bookingSandbox ? <p>Place a clinical order under the patient's active consent. The patient can schedule their appointment separately.</p> : <div className="mb-4 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          Branch selection, test pricing, doctor order history, appointment slots, and home-collection
          scheduling are not exposed on the backend doctor catalog endpoint (`LAB-002` /
          `BRANCH-002` pending).
        </div>}

        {error && <ErrorState message={error} />}
        {orderMsg && (
          <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            {orderMsg}
          </div>
        )}

        {patients.length === 0 ? (
          <EmptyState
            title="No eligible clinical-care patients"
            description="Requires an ACTIVE FULL_HISTORY consent grant with clinical access enabled."
          />
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {bookingSandbox && consentId && <label>Eligible branch<select className="block rounded border p-2" value={site} onChange={e=>{
              setSite(e.target.value);setHistory([]);setSelectedCodes([]);setOrderMsg(null);
              const selected=branches.find(b=>b.site===e.target.value);
              setCatalog((selected?.catalog??[]).map(i=>({id:i.code,test_code:i.code,name:i.name+" · "+amount(i.price)})));
            }}><option value="">Select a branch</option>{branches.map(b=><option key={b.site} value={b.site}>{b.branch}</option>)}</select></label>}
            {bookingSandbox && history.map(o=><p key={o.id}>{o.order_number} · {o.status}</p>)}
            <div>
              <label htmlFor="order-consent" className="block text-xs font-semibold text-aarogen-navy">
                Authorized Patient &amp; Disclosing Laboratory
              </label>
              <select
                id="order-consent"
                value={consentId}
                onChange={(e) => void handleSelectConsent(e.target.value)}
                className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
              >
                <option value="">Select authorized patient...</option>
                {patients.map((p) => (
                  <option key={p.consent_id} value={p.consent_id}>
                    {p.full_name} · {p.permanent_patient_id} ({p.disclosing_lab_name})
                  </option>
                ))}
              </select>
            </div>

            {catalogLoading && <LoadingState message="Loading laboratory catalog..." />}

            {!catalogLoading && consentId && catalog.length > 0 && (
              <div className="space-y-3">
                <input
                  type="search"
                  aria-label="Filter test catalog"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search test name or code..."
                  className="w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                />
                <ul className="max-h-64 divide-y divide-aarogen-border overflow-auto rounded-xl border border-aarogen-border">
                  {filteredCatalog.map((item) => {
                    const checked = selectedCodes.includes(item.test_code);
                    return (
                      <li key={item.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                        <label className="flex cursor-pointer items-center gap-2.5">
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() =>
                              setSelectedCodes((prev) =>
                                prev.includes(item.test_code)
                                  ? prev.filter((c) => c !== item.test_code)
                                  : [...prev, item.test_code]
                              )
                            }
                          />
                          <span className="font-medium text-aarogen-navy">{item.name}</span>
                        </label>
                        <span className="font-mono text-aarogen-muted">{item.test_code}</span>
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}

            <div>
              <label htmlFor="order-indication" className="block text-xs font-semibold text-aarogen-navy">
                Clinical Indication
              </label>
              <input
                id="order-indication"
                type="text"
                value={indication}
                onChange={(e) => setIndication(e.target.value)}
                placeholder="Reason for diagnostic order"
                className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
            </div>

            <Button type="submit" isLoading={submitting} disabled={!consentId || selectedCodes.length === 0}>
              Submit Diagnostic Order
            </Button>
          </form>
        )}
      </Card>
    </div>
  );
}
