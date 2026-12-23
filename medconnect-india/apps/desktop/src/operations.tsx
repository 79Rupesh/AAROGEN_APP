import {useRef,useState} from 'react'
import type {Data,Row} from './services'

type Field=[string,string,string?]
type Call=(op:string,args?:Record<string,unknown>,read?:boolean)=>void
function Scanner({call,busy,hi,card}:{call:Call,busy:boolean,hi:boolean,card:boolean}){
  const last=useRef<{text:string,at:number}>({text:'',at:0})
  const [duplicate,setDuplicate]=useState(false)
  const [invalid,setInvalid]=useState(false)
  const input=useRef<HTMLInputElement>(null)
  const field=card?'pid':'barcode'
  const title=card?(hi?'हेल्थ आईडी या कार्ड QR':'Health ID or card QR'):(hi?'नमूना बारकोड':'Sample barcode')
  return <form data-op={card?'card':'scanSample'} className="panel inline" autoComplete="off" onSubmit={e=>{
    e.preventDefault()
    const value=String(new FormData(e.currentTarget).get(field)??'')
    if(busy)return
    e.currentTarget.reset()
    input.current?.focus()
    setInvalid(false)
    if(!value)return
    const at=performance.now()
    if(value===last.current.text && at-last.current.at<5000){setDuplicate(true);return}
    last.current={text:value,at}
    setDuplicate(false)
    call(card?'card':'scanSample',{[field]:value},true)
  }}>
    <label>{title}<input ref={input} name={field} required maxLength={card?513:15} autoCapitalize="off" spellCheck={false}
      readOnly={busy} onPaste={e=>{
        const text=e.clipboardData.getData('text')
        if(text.length>(card?512:14)||/[\u0000-\u001f\u007f]/.test(text)){
          e.preventDefault();e.currentTarget.value='';setInvalid(true);setDuplicate(false)
        }
      }}/></label>
    <button disabled={busy}>{hi?'पहचानें':'Resolve'}</button>
    {invalid&&<span role="alert">{hi?'स्कैन मान्य नहीं है। दोबारा स्कैन करें।':'Invalid scan. Scan again.'}</span>}
    {duplicate&&<span role="status">{hi?'दोबारा स्कैन रोका गया':'Duplicate scan ignored'}</span>}
  </form>
}

function PrintDesk({call,busy,data,hi}:{call:Call,busy:boolean,data:Data,hi:boolean}){
  const [copies,setCopies]=useState(1)
  const [reprint,setReprint]=useState(false)
  const values=(key:string):Row[]=>Array.isArray(data[key])?data[key]:[]
  const job=values('printJob')[0]
  const booking=values('subject')[0]?.id
  if(!booking&&!job)return null
  const button=(doc_type:string,reference:Row[string])=>reference&&<button key={doc_type+reference}
    disabled={busy} data-doc={doc_type} onClick={()=>call('printAllowlist',{doc_type,reference,booking,copies,reprint},true)}>
    {doc_type} · {reference}</button>
  const decide=(decision:string)=>call('printDecision',{decision,job:job.id},true)
  return <section className="panel">
    <h3>TEST ONLY · {hi?'वर्चुअल प्रिंटर':'Virtual printer'}</h3>
    {job?<><img className="proof" alt="TEST ONLY preview" src={'data:image/png;base64,'+job.image}/>
      <div className="inline"><button disabled={busy} data-decision="submit" onClick={()=>decide('submit')}>{hi?'वर्चुअल प्रति भेजें':'Submit virtual job'}</button>
      <button disabled={busy} data-decision="cancel" onClick={()=>decide('cancel')}>{hi?'रद्द करें':'Cancel job'}</button></div></>:<>
      <div className="inline"><label>{hi?'प्रतियाँ':'Copies'}<select value={copies} onChange={e=>setCopies(Number(e.target.value))}>
        <option>1</option><option>2</option></select></label>
        <label className="inline"><input type="checkbox" checked={reprint} onChange={e=>setReprint(e.target.checked)}/>
          {hi?'पुनर्मुद्रण की पुष्टि':'Confirm reprint'}</label></div>
      <p>{hi?'पूर्वावलोकन के लिए दस्तावेज़ चुनें':'Choose a document to request a preview'}</p>
      <div className="inline">{values('samples').flatMap(r=>[button('LABEL',r.barcode),button('BARCODE',r.barcode)])}
      {button('BOOKING',booking)}
      {button('INVOICE',values('order')[0]?.invoice_id)}
      {values('refundProofs').map(r=>button('REFUND',r.id))}
      {values('receipts').map(r=>button('RECEIPT',r.id))}</div>
    </>}
  </section>
}

export function Operations({role,data,call,busy,hi}:{role:string,data:Data,call:Call,busy:boolean,hi:boolean}){
  const t=(a:string,b:string)=>hi?b:a
  const list=(name:string):Row[]=> Array.isArray(data[name])?data[name]:[]
  const act=(op:string,title:string,args:Record<string,unknown>={},fields:Field[]=[],read=false)=>
    <form data-op={op} autoComplete="off" onSubmit={e=>{
      e.preventDefault()
      const form=e.currentTarget
      const values=Object.fromEntries(new FormData(form))
      if(busy)return
      form.reset()
      call(op,{...args,...values},read)
    }}>
      {fields.map(([field,prompt,pattern])=><label key={field}>{prompt}<input required={field!=='query'} type={field==='password'?'password':'text'} name={field} maxLength={field==='health_id'?14:field==='reason'?255:128} pattern={pattern}/></label>)}
      {op==='recordPayment'&&<select name="mode" aria-label="Payment mode">{['CASH','CARD','UPI'].map(m=><option key={m}>{m}</option>)}</select>}
      <button disabled={busy}>{title}</button>
    </form>
  const health:Field=['health_id',t('Patient Health ID','रोगी स्वास्थ्य आईडी'),'[0-9]{14}']
  const reason:Field=['reason',t('Reason','कारण')]
  return <section className="operations">
    {['TECHNICIAN','RECEPTIONIST'].includes(role)&&<Scanner call={call} busy={busy} hi={hi} card={role==='RECEPTIONIST'}/>}
    {role==='RECEPTIONIST'&&<PrintDesk key={String(list('subject')[0]?.id)} data={data} call={call} busy={busy} hi={hi}/>}
    {['OWNER','BRANCH_ADMIN','TECHNICIAN'].includes(role)&&<section className="panel">
      <h3>TEST ONLY · {t('Analyzer management','एनालाइज़र प्रबंधन')}</h3>
      <p>{t('Simulators only. Pending and failures reflect the last queue snapshot before delivery.','केवल सिम्युलेटर। लंबित और असफल गणना पिछली डिलीवरी से पहले की है।')}</p>
      {act('gateway',t('Load gateway status','गेटवे स्थिति देखें'),{},[],true)}
      {list('machines').map(m=><p key={String(m.id)} data-device-state={m.status}>
        <strong>{m.display_name}</strong> · {m.profile} · {m.connection} · {t('Credential','क्रेडेंशियल')} {m.status}<br/>
        {t('Messages','संदेश')} {m.messages} · {t('Pending at send','भेजते समय लंबित')} {m.pending??'—'} · {t('Staged','समीक्षा के लिए')} {m.accepted} · {t('Quarantined','रोके गए')} {m.quarantined}<br/>
        {t('Last accepted','पिछली स्वीकृति')} {m.last_accepted??'—'} · {t('Last rejection','पिछली अस्वीकृति')} {m.last_error??'—'}
      </p>)}
      {role==='TECHNICIAN'&&list('incoming').filter(r=>r.status==='STAGED').map(r=><fieldset key={String(r.id)} disabled={r.mapping_status!=='APPROVED'}>
        <legend>{r.serial} · {r.barcode} · {r.source_code} → {r.code} · v{r.version}</legend>
        <p>{r.profile} · {r.mapping_status} · {r.review} · QC {r.qc??t('Pending','लंबित')}</p>
        <p>{r.observed} {r.unit} · {t('QC review required','QC समीक्षा आवश्यक')}</p>
        {act('gatewayEnter',t('Confirm staged observation','अवलोकन की पुष्टि करें'),{result_id:r.id})}
      </fieldset>)}
    </section>}
    {role==='OWNER'&&act('inventory',t('Laboratory inventory','प्रयोगशाला भंडार'),{},[],true)}
    {['OWNER','BRANCH_ADMIN','RECEPTIONIST'].includes(role)&&<>
      {act('financeSummary',t('Financial summary','वित्तीय सारांश'),{},[],true)}
      {act('financeInvoices',t('Load searchable invoices','बिल सूची देखें'),{},[['query',t('Order search','ऑर्डर खोज')]],true)}
      {act('financeRefunds',t('Load refund queue','रिफंड कतार देखें'),{},[],true)}
    </>}
    {['OWNER','BRANCH_ADMIN'].includes(role)&&<>
      {act('financeLedger',t('Financial ledger','वित्तीय खाता-बही'),{},[],true)}
      {act('financeSettlements',t('Load settlement items','सेटलमेंट आइटम देखें'),{},[],true)}
      {act('financeReconExceptions',t('Load reconciliation exceptions','विसंगति अपवाद देखें'),{},[],true)}
    </>}
    {['OWNER','BRANCH_ADMIN','RECEPTIONIST'].includes(role)&&list('financeInvoices').filter(inv=>Number(inv.refundable_minor??0)>0).map(inv=>{
      const pos=Array.isArray(inv.payment_orders)?(inv.payment_orders as Row[]):[]
      const cap=pos.filter(p=>['CAPTURED','PARTIALLY_REFUNDED'].includes(String(p.status)))
      if(!cap.length)return null
      return <fieldset key={String(inv.id)}><legend>{String(inv.order_number)} · ₹{String(inv.paid)} · {t('Refundable','रिफंड योग्य')} ₹{(Number(inv.refundable_minor)/100).toFixed(2)}</legend>
        <form data-op="financeRefundRequest" autoComplete="off" onSubmit={e=>{
          e.preventDefault()
          const fd=new FormData(e.currentTarget)
          call('financeRefundRequest',{invoice_id:inv.id,payment_order_id:fd.get('payment_order_id'),amount:fd.get('amount'),reason:fd.get('reason')},false)
          e.currentTarget.reset()
        }}>
          <select name="payment_order_id" aria-label="Payment order">
            {cap.map(p=><option key={String(p.id)} value={String(p.id)}>₹{String(p.amount)} · {String(p.provider_tx_ref??p.status)}</option>)}
          </select>
          <input required name="amount" aria-label={t('Refund amount','रिफंड राशि')} placeholder={t('Refund amount','रिफंड राशि')} pattern="[0-9]+([.][0-9]{1,2})?" />
          <input required name="reason" aria-label={t('Reason','कारण')} placeholder={t('Reason','कारण')} maxLength={240} />
          <button disabled={busy}>{t('Request refund','रिफंड अनुरोध')}</button>
        </form>
      </fieldset>
    })}
    {['OWNER','BRANCH_ADMIN'].includes(role)&&list('financeRefunds').map(rf=><fieldset key={String(rf.id)}>
      <legend>{String(rf.order_number)} · ₹{String(rf.amount)} · {String(rf.status)}</legend>
      <p>{String(rf.reason)}{rf.decision_note?` · ${String(rf.decision_note)}`:''}</p>
      {rf.status==='REQUESTED'&&act('financeRefundReview',t('Start review','समीक्षा शुरू करें'),{refund_id:rf.id,action:'UNDER_REVIEW'},[['decision_note',t('Decision note','निर्णय टिप्पणी')]])}
      {role==='OWNER'&&rf.status==='UNDER_REVIEW'&&act('financeRefundApprove',t('Approve refund','रिफंड स्वीकृत करें'),{refund_id:rf.id},[['decision_note',t('Approval note','स्वीकृति टिप्पणी')]])}
    </fieldset>)}
    {role==='OWNER'&&<>
      {act('financeSettlementImport',t('Import synthetic settlement','सेटलमेंट आयात करें'),{},[['batch_ref',t('Batch ref','बैच संदर्भ')],['provider_tx_ref',t('Provider tx ref','लेनदेन संदर्भ')],['settled_amount',t('Settled amount','राशि'),'[0-9]+([.][0-9]{1,2})?']])}
      {list('financeSettlementItems').filter(it=>['MISSING_INTERNAL','MISSING_PROVIDER','AMOUNT_MISMATCH','UNMATCHED_REFUND'].includes(String(it.match_status))).map(it=>
        <fieldset key={String(it.id)}><legend>{String(it.batch_ref)} · {String(it.provider_tx_ref)} · {String(it.match_status)}</legend>
          {act('financeSettlementResolve',t('Resolve discrepancy','विसंगति हल करें'),{item_id:it.id},[['resolution_note',t('Resolution note','समाधान टिप्पणी')]])}
        </fieldset>)}
      {list('financeRecon').filter(ex=>ex.status==='OPEN').map(ex=>
        <fieldset key={String(ex.id)}><legend>{String(ex.reason)} · {String(ex.status)}</legend>
          {act('financeReconResolve',t('Resolve exception','अपवाद हल करें'),{exception_id:ex.id},[['resolution_note',t('Resolution note','समाधान टिप्पणी')]])}
        </fieldset>)}
    </>}
    {role==='BRANCH_ADMIN'&&list('invoices').filter(r=>r.status==='UNPAID' && Number(r.paid_amount)===0).map(r=>
      <fieldset key={String(r.id)}><legend>{String(r.id)} · {r.total_amount}</legend>
        {act('voidInvoice',t('Void unpaid invoice','अवैतनिक बिल रद्द करें'),{invoice_id:r.id,revision:r.revision},[reason,['password',t('Confirm your password','पासवर्ड की पुष्टि करें')]])}
      </fieldset>)}
    {role==='RECEPTIONIST'&&list('queue').map(r=>{
      const args={booking:r.id}
      return <fieldset key={String(r.id)} data-booking={r.reference}><legend>{r.reference} · {r.status}</legend>
        {r.status==='CONFIRMED'&&<>
          {r.method==='BRANCH'&&act('checkIn',t('Check in and create order','चेक इन और ऑर्डर बनाएँ'),args,[health])}
          {act('cancelBooking',t('Cancel appointment','बुकिंग रद्द करें'),args,[reason])}
        </>}
        {r.status==='CHECKED_IN'&&<>
          {act('booking',t('View order','ऑर्डर देखें'),{reference:r.id},[],true)}
          {r.method==='BRANCH'&&act('collectSample',t('Collect sample','नमूना संग्रह'),args,[['barcode',t('Order barcode','ऑर्डर बारकोड')]])}
          {act('createInvoice',t('Issue invoice','बिल बनाएँ'),args)}
          {act('recordPayment',t('Record payment','भुगतान दर्ज करें'),args,[['amount',t('Amount','राशि'),'[0-9]+([.][0-9]{1,2})?']])}
        </>}
      </fieldset>})}
    {role==='PHLEBOTOMIST'&&list('visits').map(r=><fieldset key={String(r.booking)}>
      <legend>{r.reference} · {r.phase}</legend>
      {r.phase==='ASSIGNED'?<>
        {act('collectionAddress',t('Show assigned address','पता देखें'),{booking:r.booking},[],true)}
        {act('visitCollect',t('Confirm collection','संग्रह की पुष्टि'),{booking:r.booking},[health])}
      </>:r.phase==='COLLECTED'&&act('visitHandoff',t('Confirm handoff','हस्तांतरण की पुष्टि'),{booking:r.booking})}
    </fieldset>)}
    {role==='TECHNICIAN'&&list('bench').map(r=><fieldset key={String(r.result_id)} data-sample={r.barcode}>
      <legend>{r.barcode} · {r.parameter_name} · {r.sample_status} · {r.result_status}</legend>
      {act('receiveSample',t('Receive sample','नमूना प्राप्त करें'),{barcode:r.barcode})}
      {r.sample_status==='RECEIVED_LAB'&&r.result_status==='RAW_MACHINE_UNVERIFIED'&&<>
        {act('enterResult',t('Save observation','अवलोकन सहेजें'),{barcode:r.barcode,result_id:r.result_id},[['serial',t('Bound analyzer serial','एनालाइज़र क्रमांक')],['observed_value',t('Observed value','दर्ज मान')+' '+(r.unit??'')]])}
        {act('reviewResults',t('Review with QC','QC के साथ समीक्षा'),{barcode:r.barcode,result_ids:[r.result_id]})}
      </>}
    </fieldset>)}
    {['TECHNICIAN','PATHOLOGIST'].includes(role)&&<>
      {act('qcPolicies',t('QC policies','QC नीतियाँ'),{},[],true)}
      {act('correctionList',t('Correction requests','संशोधन अनुरोध'),{},[],true)}
    </>}
    {role==='TECHNICIAN'&&list('changes').map(r=><fieldset key={String(r.source)}><legend>{r.order_number} · V{r.version}</legend>
      {act('correctionCreate',t('Request clinical correction','संशोधन अनुरोध भेजें'),{order:r.family,source:r.source,version:r.version},[reason])}
    </fieldset>)}
    {role==='PATHOLOGIST'&&act('workstationStatus',t('Check signing policy','हस्ताक्षर नीति देखें'),{},[],true)}
  </section>
}
