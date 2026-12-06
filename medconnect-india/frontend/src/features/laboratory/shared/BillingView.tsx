"use client";
import { useState, useEffect, useCallback, useRef } from "react";
import { useAuth } from "@/lib/auth-context";
import { apiFetch, getApiErrorMessage } from "@/lib/api";

type Item = { code: string; name: string; price: number };
type Bill = { cancellation_reason: string | null; id: string; order_number: string; lab_mrn: string; laboratory_name: string; created_at: string;
  subtotal: number; discount: number; tax: number; total: number; paid: number; due: number; items: Item[];
  receipts: {id: string; mode: string; amount: number; created_at: string}[] };
type Order = { id: string; order_number: string; lab_mrn: string; booked_items: Item[] };
const money = (value: number) => Number(value).toLocaleString("en-IN", {style:"currency",currency:"INR"});
const box = "space-y-3 rounded-2xl border bg-white p-5";
const input = "rounded-lg border px-3 py-2 text-sm";
const button = "rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50";

async function readResponse(url: string, body?: object) {
  const res = await apiFetch(url, body ? {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)} : {});
  if (!res.ok) throw new Error(await getApiErrorMessage(res));
  return res.json();
}

export function BillingView({ role }: { role?: string }) {
  const {user} = useAuth();
  const lab = user?.memberships.find(m => m.is_active && m.role === role);
  const base = "/laboratories/" + lab?.laboratory_id + "/billing";
  const [bills,setBills] = useState<Bill[]>([]);
  const [expenses,setExpenses]=useState<{id:string;description:string;amount:number}[]>([]);
  const [orders,setOrders] = useState<Order[]>([]);
  const [day,setDay] = useState(() => new Intl.DateTimeFormat("en-CA",{timeZone:"Asia/Kolkata"}).format(new Date()));
  const [collections,setCollections] = useState<{mode:string;collected:number;receipts:number}[]>([]);
  const [busy,setBusy] = useState(true);
  const [message,setMessage] = useState("");
  const [failure,setFailure] = useState("");
  const [search,setSearch] = useState("");
  const [printId,setPrintId] = useState("");
  const [summary,setSummary] = useState(false);
  const paymentAttempt = useRef(new Map<string,string>());
  const refresh = useCallback(async () => {
    if (!user || (role && !lab)) return;
    setBusy(true);
    try {
      const data = await readResponse(role ? base : "/patients/me/bills");
      setBills(role ? data.invoices : data); setOrders(role ? data.unbilled : []);
      if (role) setCollections(await readResponse(base + "/collections?day=" + day));
      if(role==="LAB_ADMIN")setExpenses(await readResponse(base+"/expenses?day="+day));
      setFailure("");
    } catch(e) { setFailure(e instanceof Error ? e.message : "Could not load billing."); }
    finally { setBusy(false); }
  },[user,role,lab,base,day]);
  useEffect(()=>{void refresh();},[refresh]);

  async function save(event: React.FormEvent<HTMLFormElement>, bill?: Bill) {
    event.preventDefault();
    const form=event.currentTarget;
    const values=Object.fromEntries(new FormData(form));
    const key=JSON.stringify([bill?.id, values]);
    if(!paymentAttempt.current.has(key)) paymentAttempt.current.set(key,crypto.randomUUID());
    setBusy(true);setFailure("");setMessage("");
    try {
      if(bill) await readResponse(base+"/invoices/"+bill.id+"/payments",{...values,request_id:paymentAttempt.current.get(key)});
      else await readResponse(base+"/invoices",values);
      paymentAttempt.current.delete(key);form.reset();await refresh();setMessage(bill ? "Payment recorded." : "Invoice issued.");
    } catch(e) {setFailure(e instanceof Error ? e.message : "Could not save.");}
    finally {setBusy(false);}
  }

  return <main className="space-y-5">
    <h1 className="text-3xl font-semibold text-slate-900">{role ? "Billing and collections" : "My bills and payments"}</h1>
    {failure && <p role="alert" className="text-red-700">{failure}</p>}{message && <p role="status">{message}</p>}
    {role && <section className={box}><h2 className="font-bold">Issue an invoice</h2>
      {orders.length ? <form className="flex flex-wrap items-end gap-3" onSubmit={e=>save(e)}>
        <label>Order<select className={input} name="order_id" required>{orders.map(o=><option value={o.id} key={o.id}>{o.order_number} · {o.lab_mrn} · {money(o.booked_items.reduce((sum,item)=>sum+Number(item.price),0))}</option>)}</select></label>
        <label>Discount ₹ <input className={input} name="discount" type="number" min="0" step=".01" defaultValue="0" required/></label>
        <label>Applicable tax ₹ <input className={input} name="tax" type="number" min="0" step=".01" defaultValue="0" required/></label>
        <button disabled={busy} className={button}>Issue invoice</button></form> : <p>No orders awaiting billing with recorded prices.</p>}
      </section>}
    {role && <section className={box}><h2 className="font-bold">Daily collections</h2><label>Collection date (India) <input className={input} type="date" value={day} onChange={e=>{if(e.target.value)setDay(e.target.value);}}/></label>
      {collections.map(c=><p key={c.mode}>{c.mode} · {c.receipts} receipts · {money(c.collected)}</p>)}{!busy && !collections.length && <p>No collections for this date.</p>}</section>}
    {role==="LAB_ADMIN" && <section className={box}><h2 className="font-bold">Expenses for {day}</h2>
      <form className="flex flex-wrap gap-3" onSubmit={async e=>{e.preventDefault();const form=e.currentTarget;const values=Object.fromEntries(new FormData(form));const key=JSON.stringify(["expense",day,values]);
        if(!paymentAttempt.current.has(key))paymentAttempt.current.set(key,crypto.randomUUID());setBusy(true);
        try{await readResponse(base+"/expenses",{...values,spent_on:day,request_id:paymentAttempt.current.get(key)});paymentAttempt.current.delete(key);form.reset();await refresh();setMessage("Expense recorded.");}
        catch(err){setFailure(err instanceof Error?err.message:"Could not record expense.");}finally{setBusy(false);}}}>
        <label>Description <input className={input} name="description" minLength={2} maxLength={180} required/></label>
        <label>Expense ₹ <input className={input} type="number" name="amount" min=".01" step=".01" required/></label><button className={button} disabled={busy}>Record expense</button></form>
      {expenses.map(x=><p key={x.id}>{x.description} · {money(x.amount)}</p>)}<p>Total expenses {money(expenses.reduce((n,x)=>n+Number(x.amount),0))}</p></section>}
    <div className="flex gap-3"><input aria-label="Search invoices" placeholder="Search order, MRN or invoice" className={input} value={search} onChange={e=>setSearch(e.target.value)}/><button onClick={refresh} disabled={busy}>Refresh</button></div>
    {busy && <p>Loading billing records…</p>}{!busy && !bills.length && <p>No invoices issued yet.</p>}
    {bills.filter(b=>[b.id,b.order_number,b.lab_mrn].join(" ").toLowerCase().includes(search.toLowerCase())).map(b=><article key={b.id} className={box+" break-words"}>
      <div className={printId===b.id ? "invoice-print" : ""}><h2 className="font-bold">{b.laboratory_name} · Invoice</h2><p>{b.id}</p>{b.cancellation_reason&&<p>Cancelled · {b.cancellation_reason}</p>}<p>{new Date(b.created_at).toLocaleDateString("en-IN")} · {b.order_number} · {b.lab_mrn}</p>
        <div className={summary && printId===b.id ? "print:hidden" : ""}>{b.items.map(item=><p key={item.code}>{item.name} · {money(item.price)}</p>)}</div>
        <p>Subtotal {money(b.subtotal)} · Discount {money(b.discount)} · Tax {money(b.tax)}</p><p className="font-bold">Total {money(b.total)} · Paid {money(b.paid)} · Due {money(b.due)}</p>
        {b.receipts.map(r=><p className="text-xs" key={r.id}>Receipt {r.id} · {r.mode} · {money(r.amount)} · {new Date(r.created_at).toLocaleDateString("en-IN")}</p>)}</div>
      <div className="flex gap-3">{["Detailed","Summary"].map((label,i)=><button key={label} onClick={()=>{setPrintId(b.id);setSummary(Boolean(i));setTimeout(()=>window.print(),100);}}>Print {label.toLowerCase()}</button>)}</div>
      {role==="LAB_ADMIN" && !b.cancellation_reason && Number(b.paid)===0 && <details><summary>Cancel unpaid invoice</summary><form onSubmit={async e=>{e.preventDefault();const reason=new FormData(e.currentTarget).get("reason");setBusy(true);try{await readResponse(base+"/invoices/"+b.id+"/cancel",{reason});await refresh();setMessage("Invoice cancelled.");}catch(e){setFailure(e instanceof Error?e.message:"Cancellation failed.");}finally{setBusy(false);}}}><label>Reason <input className={input} required name="reason" minLength={3} maxLength={240}/></label> <button disabled={busy}>Confirm cancellation</button></form></details>}
      {role && Number(b.due)>0 && <form className="flex flex-wrap gap-3" onSubmit={e=>save(e,b)}><label>Amount ₹ <input className={input} name="amount" type="number" step=".01" min=".01" max={b.due} required/></label>
        <label>Mode <select className={input} name="mode">{["CASH","UPI","CARD","BANK"].map(m=><option key={m}>{m}</option>)}</select></label><button disabled={busy} className={button}>Record payment</button></form>}</article>)}
    <style>{'@media print {body:has(.invoice-print) * { visibility:hidden } .invoice-print,.invoice-print * { visibility:visible!important } .invoice-print { position:absolute; left:1cm; top:1cm; width:90%; color:black; background:white; } }'}</style>
  </main>;
}
