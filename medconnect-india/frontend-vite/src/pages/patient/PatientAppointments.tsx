import { useEffect, useRef, useState } from "react";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { apiFetch } from "@/lib/api/client";
import { amount, appointments, branchPath, localTime, message, send } from "@/lib/api/appointments";
import type { Appointment, Branch, Offer, Quote } from "@/lib/api/appointments";

const control = "block w-full rounded-lg border border-aarogen-border bg-white px-3 py-2";
function BookingForm({ branch, onSaved }: { branch: Branch; onSaved: (b: Appointment) => void }) {
  const [day, setDay] = useState("");
  const [catalog, setCatalog] = useState<Offer[]>([]);
  const [codes, setCodes] = useState<string[]>([]);
  const [home, setHome] = useState(false);
  const [pin, setPin] = useState("");
  const [address, setAddress] = useState("");
  const [quote, setQuote] = useState<Quote | null>(null);
  const [start, setStart] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState("");
  const key = useRef({ input: "", id: "" });
  const base = branchPath(branch.lab, branch.site);
  const profile = branch.profile;
  useEffect(() => {
    const abort = new AbortController();
    setCatalog([]); setCodes([]); setQuote(null); setStart(""); setError("");
    if (day) apiFetch<Offer[]>(base + "/catalog?day=" + day, { signal: abort.signal })
      .then(items => { if (!abort.signal.aborted) setCatalog(items); })
      .catch(e => { if (!abort.signal.aborted) setError(message(e)); });
    return () => abort.abort();
  }, [base, day]);

  const selection = JSON.stringify({ codes, method: home ? "HOME" : "BRANCH", pin: home ? pin : null });
  useEffect(() => {
    const abort = new AbortController();
    setQuote(null); setStart(""); setDone(""); setError("");
    if (day && codes.length && (!home || /^[1-9][0-9]{5}$/.test(pin))) {
      apiFetch<Quote>(base + "/availability", { method: "POST", signal: abort.signal, body: JSON.stringify({ day, ...JSON.parse(selection) }) })
        .then(value => { if (!abort.signal.aborted) setQuote(value); })
        .catch(e => { if (!abort.signal.aborted) setError(message(e)); });
    }
    return () => abort.abort();
  }, [base, selection, day, codes.length, home, pin]);

  async function confirm() {
    if (!quote || !start || busy) return;
    const input = JSON.stringify({ ...JSON.parse(selection), starts: start, expected_total: quote.total, address: home ? address.trim() : null });
    if (key.current.input !== input) key.current = { input, id: crypto.randomUUID() };
    setBusy(true); setError("");
    try {
      const booking = await send<Appointment>(base + "/bookings", { ...JSON.parse(input), request_id: key.current.id });
      setDone(booking.reference); onSaved(booking);
    } catch (e) { setError(message(e)); }
    finally { setBusy(false); }
  }
  return <Card title={branch.branch} subtitle={branch.laboratory}>
    <p>{profile.address}, {profile.city} {profile.pin} · {profile.contact} {profile.email}</p>
    <p>{profile.opens.slice(0,5)}–{profile.closes.slice(0,5)} · {profile.timezone}</p>
    {profile.closed ? <p>Bookings temporarily closed.</p> :
      <fieldset disabled={busy} className="mt-4 grid gap-3">
        <label>Appointment date<input className={control} type="date" value={day} onChange={e => setDay(e.target.value)} /></label>
        {day && !catalog.length && <p>No available tests for this date.</p>}
        {catalog.map(o => <label key={o.code} className="flex items-center gap-2">
          <input type="checkbox" checked={codes.includes(o.code)} onChange={e => setCodes(e.target.checked ? [...codes,o.code] : codes.filter(c => c !== o.code))} />
          {o.name} · {amount(o.price)} {o.component_codes?.length ? "(" + o.component_codes.join(", ") + ")" : ""}
        </label>)}
        <label>Collection method<select className={control} value={home ? "HOME" : "BRANCH"} onChange={e => setHome(e.target.value === "HOME")}>
          <option value="BRANCH">At the branch</option>{profile.service_pins.length > 0 && <option value="HOME">Home collection</option>}
        </select></label>
        {home && <><label>Collection PIN<input className={control} value={pin} maxLength={6} onChange={e => setPin(e.target.value)} /></label>
          <label>Collection address<input className={control} value={address} maxLength={240} onChange={e => { setAddress(e.target.value); setDone(""); }} /></label></>}
        {quote && <><label>Available time<select className={control} value={start} onChange={e => { setStart(e.target.value); setDone(""); }}>
          <option value="">Choose a time</option>{quote.slots.map(s => <option value={s.starts} key={s.starts}>{localTime(s.starts, quote.timezone)}</option>)}
        </select></label>
          {!quote.slots.length && <p>No slots available for this selection.</p>}
          <p>Total {amount(quote.total)} {home && "including collection fee " + amount(quote.fee)}</p>
          <Button onClick={() => void confirm()} disabled={!start || !!done || (home && address.trim().length < 5)}>Confirm appointment</Button></>}
      </fieldset>}
    {error && <p role="alert">{error}</p>}{done && <p role="status">Booking confirmed · {done}</p>}
  </Card>;
}

function BookingActions({ booking, change }: { booking: Appointment; change: (b: Appointment) => void }) {
  const [reason, setReason] = useState("");
  const [day, setDay] = useState("");
  const [pin, setPin] = useState("");
  const [slots, setSlots] = useState<Quote | null>(null);
  const [starts, setStarts] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const base = branchPath(booking.lab,booking.site);
  async function action(kind: "times" | "cancel" | "reschedule") {
    setBusy(true); setError("");
    try {
      if (kind === "times") {
        setSlots(await send<Quote>(base + "/availability", { day, codes: booking.items.map(i => i.code), method: booking.method,
          pin: booking.method === "HOME" ? pin : null }));
      } else change(await send<Appointment>(base + "/bookings/" + booking.id + "/" + kind, kind === "cancel" ? { reason } : { reason, starts }));
    } catch (e) { setError(message(e)); } finally { setBusy(false); }
  }
  return <details><summary>Manage appointment</summary><fieldset disabled={busy} className="grid gap-2 py-2">
    <label>Reason<input className={control} value={reason} onChange={e => setReason(e.target.value)} /></label>
    <Button variant="outline" disabled={reason.trim().length < 3} onClick={() => void action("cancel")}>Cancel appointment</Button>
    <label>New date<input className={control} type="date" value={day} onChange={e => { setDay(e.target.value); setSlots(null); setStarts(""); }} /></label>
    {booking.method === "HOME" && <label>Collection PIN<input className={control} value={pin} onChange={e => {setPin(e.target.value); setSlots(null); setStarts("");}} /></label>}
    <Button variant="outline" disabled={!day} onClick={() => void action("times")}>Find new times</Button>
    {slots && <label>New time<select className={control} value={starts} onChange={e => setStarts(e.target.value)}><option value="">Select time</option>
      {slots.slots.map(s => <option key={s.starts} value={s.starts}>{localTime(s.starts,slots.timezone)}</option>)}</select></label>}
    <Button disabled={!starts || reason.trim().length < 3} onClick={() => void action("reschedule")}>Reschedule appointment</Button>
  </fieldset>{error && <p role="alert">{error}</p>}</details>;
}

export function PatientAppointments() {
  const [input,setInput] = useState("");
  const [search,setSearch] = useState("");
  const [page,setPage] = useState(0);
  const [coordinates,setCoordinates] = useState("");
  const [branches,setBranches] = useState<Branch[]>([]);
  const [site,setSite] = useState("");
  const [bookings,setBookings] = useState<Appointment[]>([]);
  const [error,setError] = useState("");
  const [historyError,setHistoryError] = useState("");
  const [loading,setLoading] = useState(true);
  useEffect(() => {
    const abort = new AbortController(); setLoading(true); setSite(""); setBranches([]); setError("");
    apiFetch<Branch[]>(appointments + "/directory?q=" + encodeURIComponent(search) + "&offset=" + page*25 + coordinates, { signal: abort.signal })
      .then(v => { if (!abort.signal.aborted) setBranches(v); }).catch(e => { if (!abort.signal.aborted) setError(message(e)); })
      .finally(() => { if (!abort.signal.aborted) setLoading(false); });
    return () => abort.abort();
  },[search,page,coordinates]);
  useEffect(() => { apiFetch<Appointment[]>(appointments + "/me").then(setBookings).catch(e => setHistoryError(message(e))); },[]);
  const branch = branches.find(b => b.site===site);
  function change(b: Appointment) {setBookings(prev => [b,...prev.filter(other => other.id!==b.id)]);}
  return <div className="space-y-5">
    <Card title="Book a laboratory appointment">
      <form className="grid gap-3" onSubmit={e => {e.preventDefault(); setSearch(input); setPage(0);}}>
        <label>Search laboratories, places or tests<input className={control} value={input} onChange={e => setInput(e.target.value)} /></label>
        <div className="flex gap-2"><Button type="submit">Search</Button><Button type="button" variant="outline" onClick={() => {
          if (!navigator.geolocation) {setError("Device location unavailable."); return;}
          navigator.geolocation.getCurrentPosition(p => setCoordinates("&latitude=" + p.coords.latitude + "&longitude=" + p.coords.longitude), () => setError("Location unavailable. Search by place or PIN."));
        }}>Use my location</Button></div>
      </form>
      {loading ? <p>Searching…</p> : <label>Laboratory and branch<select className={control} value={site} onChange={e => setSite(e.target.value)}>
        <option value="">Choose a branch</option>{branches.map(b => <option key={b.site} value={b.site}>{b.laboratory} · {b.branch} · {b.profile.city}{b.distance_km != null && " · ~" + b.distance_km + " km"}</option>)}
      </select></label>}
      {!loading && !branches.length && !error && <p>No verified branches found.</p>}
      {page>0 && <Button variant="outline" onClick={() => setPage(page-1)}>Previous branches</Button>}
      {branches.length===25 && <Button variant="outline" onClick={() => setPage(page+1)}>More branches</Button>}
      {error && <p role="alert">{error}</p>}
    </Card>
    {branch && <BookingForm key={branch.site} branch={branch} onSaved={change} />}
    <Card title="My appointments">{historyError && <p role="alert">{historyError}</p>}
      {!historyError && !bookings.length && <p>No appointments yet.</p>}
      <ul className="divide-y">{bookings.map(b => <li key={b.id} className="py-3">
        <strong>{b.reference}</strong> · {b.status} <p>{localTime(b.starts,b.timezone)} · {b.timezone} · {amount(b.total)}</p>
        <p>{b.items.map(i => i.name).join(", ")}</p>{b.status==="CONFIRMED" && <BookingActions booking={b} change={change} />}
      </li>)}</ul>
    </Card></div>;
}
