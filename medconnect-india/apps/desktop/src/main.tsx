import {Operations} from './operations'
import {useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Bell, Building2, ChevronRight, ClipboardList, Globe2, LogOut, Menu, RefreshCw, Search, Settings, ShieldCheck, UserRound} from 'lucide-react'
import {type Data,type Row,type Language,type Identity,type Preferences,type Page,endSession,matching,message,selected,send} from './services'
import {label} from './localization'
import packageInfo from '../package.json'
import './style.css'

const logo=new URL('../logo.png',import.meta.url).href
const pages={work:ClipboardList,inbox:Bell,settings:Settings}

function App(){
  const [language,setLanguage]=useState<Language>('en')
  const [user,setUser]=useState<Identity>()
  const [scope,setScope]=useState('')
  const [page,setPage]=useState<Page>('work')
  const [data,setData]=useState<Data>({})
  const [search,setSearch]=useState('')
  const [category,setCategory]=useState('')
  const [offset,setOffset]=useState(0)
  const [count,setCount]=useState<number>()
  const [error,setError]=useState('')
  const [note,setNote]=useState('')
  const [busy,setBusy]=useState(false)
  const [collapsed,collapse]=useState(false)
  const [mode,setMode]=useState<'login'|'recovery'|'reset'|'verify'>('login')
  const generation=useRef(0)
  const working=useRef(false)
  const last=useRef(Date.now())
  const hi=language==='hi'
  const t=(en:string,hindi:string)=>hi?hindi:en
  const name=(key:string)=>label(key,language)
  const site=user && selected(user,scope)

  // Keep only the current screen's request IDs until the server acknowledges the write.
  const attempts=useRef(new Map<string,string>())
  function empty(){
    attempts.current.clear()
    setData({});setSearch('');setCategory('');setOffset(0);setCount(undefined)
    setPage('work');setNote('');setScope('');setUser(undefined);setMode('login')
  }
  async function logout(reason=''){
    const key=++generation.current
    empty(); setError(reason); setBusy(true); working.current=true
    try{ await endSession() }catch{ if(generation.current===key) setError(reason||'logout') }
    finally{ if(generation.current===key){setBusy(false);working.current=false} }
  }

  async function run(task:(valid:()=>boolean)=>Promise<void>,quiet=false){
    if(working.current)return
    const key=generation.current
    const valid=()=>key===generation.current
    working.current=true
    if(!quiet){setBusy(true);setError('');setNote('')}
    try{await task(valid)}
    catch(e){
      if(!valid())return
      if(!quiet && (e==='input'||e==='limit'))setError(e)
      else await logout(typeof e==='string'?e:'invalid')
    }
    finally{ if(valid()){working.current=false;if(!quiet)setBusy(false)} }
  }

  useEffect(()=>{
    if(!user && mode!=='verify') return
    last.current=Date.now()
    const touch=()=>{last.current=Date.now()}
    const timer=setInterval(()=>{
      if(Date.now()-last.current>=300000 || (user && Date.now()>=user.expires*1000)) void logout('session')
    },1000)
    const check=()=>{
      if(!scope || !user)return
      void run(async valid=>{
        const current=await send<Identity>('check',{scope})
        if(valid() && (!selected(current,scope)||JSON.stringify(user.options)!==JSON.stringify(current.options))) throw 'denied'
      },true)
    }
    const recheck=setInterval(check,20000)
    const lockHidden=()=>{if(document.hidden)void logout()}
    window.addEventListener('keydown',touch);window.addEventListener('pointerdown',touch)
    document.addEventListener('visibilitychange',lockHidden)
    window.addEventListener('focus',check)
    return ()=>{
      clearInterval(timer);clearInterval(recheck)
      window.removeEventListener('keydown',touch);window.removeEventListener('pointerdown',touch)
      document.removeEventListener('visibilitychange',lockHidden)
      window.removeEventListener('focus',check)
    }
  },[user,scope,mode])

  function accept(current:Identity){
    if(current.challenge){setMode('verify');return}
    if(!current.options?.length || !current.prefs || !(current.expires*1000>Date.now()))throw 'invalid'
    setLanguage(current.prefs.language);setUser(current);setMode('login')
  }

  async function load(valid:()=>boolean,next:Page,key:string,start=0,filter=''){
    setData({});setSearch('');setOffset(start);setCategory(filter);setPage(next)
    if(key!==scope){attempts.current.clear();setCount(undefined);setScope(key)}
    if(next==='settings'){
      const current=await send<Identity>('current')
      if(!valid())return
      if(!selected(current,key))throw 'denied'
      accept(current);return
    }
    const result=await send<Data>(next,next==='work'?{scope:key,offset:start}:{scope:key,offset:start,category:filter})
    if(!valid())return
    setData(result)
    if(!filter && typeof result.unread==='number')setCount(result.unread)
  }
  const go=(next:Page,key=scope,start=0,filter='')=>run(valid=>load(valid,next,key,start,filter))
  const status=<>{busy && <p role="status">{t('Checking access…','अनुमति की जाँच हो रही है…')}</p>}
    {error && <p role="alert">{message(error,language)}</p>}{note && <p role="status">{note}</p>}</>
  const brand=<img src={logo} alt="AAROGEN" />
  const signout=<button className="plain" id="logout" onClick={()=>void logout()}><LogOut size={17}/>{t('Sign out','लॉगआउट')}</button>
  const changeLanguage=<button className="plain" onClick={()=>setLanguage(hi?'en':'hi')}><Globe2 size={17}/>{hi?'English':'हिन्दी'}</button>
  const badge=<span className="badge">TEST ONLY · {packageInfo.version}</span>

  if(!user){
    const title={login:t('Sign in','लॉगिन'),verify:t('Verify access','प्रवेश सत्यापित करें'),recovery:t('Request recovery','रिकवरी अनुरोध'),reset:t('Reset password','पासवर्ड बदलें')}[mode]
    return <main className="entry">
      <section className="welcome">
        {brand}<div><small>AAROGEN / LABORATORY</small>
        <h1>{t('Laboratory workspace','प्रयोगशाला कार्यक्षेत्र')}</h1>
        <p>{t('Use your assigned staff account. Select an authorized branch after verification.','अपने स्टाफ खाते से लॉगिन करें। सत्यापन के बाद अधिकृत शाखा चुनें।')}</p></div>
        <footer><ShieldCheck/>{t('Isolated test environment • Synthetic accounts only','अलग टेस्ट वातावरण • केवल नकली टेस्ट खाते')}</footer>
      </section>
      <section className="login">
        <header>{badge}{changeLanguage}</header>
        <form key={mode} autoComplete="off" onSubmit={e=>{
          e.preventDefault()
          if(working.current)return
          const form=e.currentTarget
          const fields=Object.fromEntries(new FormData(form))
          form.reset()
          void run(async valid=>{
            const reply=await send<Identity>(mode,fields)
            if(!valid())return
            if(mode==='login'||mode==='verify')accept(reply)
            else{
              setNote(mode==='reset'?t('Password updated.','पासवर्ड बदला गया।'):t('If eligible, check your recovery channel.','अपना पंजीकृत रिकवरी माध्यम देखें।'))
              setMode(mode==='reset'?'login':'reset')
            }
          })
        }}>
          <h2>{title}</h2>
          {(mode==='login'||mode==='recovery') && <label>{t('Staff email','स्टाफ ईमेल')}<input name="email" type="email" maxLength={254} required autoFocus/></label>}
          {mode==='reset' && <label>{t('Reset token','रीसेट टोकन')}<input name="token" type="password" required maxLength={256}/></label>}
          {(mode==='login'||mode==='reset') && <label>{t('Password','पासवर्ड')}<input name="password" type="password" required maxLength={128} autoComplete="new-password"/></label>}
          {mode==='verify' && <label>{t('Authenticator or recovery code','ऑथेंटिकेटर या रिकवरी कोड')}<input type="password" name="code" autoFocus minLength={6} maxLength={32} required/></label>}
          <button id="continue" disabled={busy}>{title}<ChevronRight size={18}/></button>
          {status}
        </form>
        {mode==='verify'?signout:<button className="plain" disabled={busy} onClick={()=>{setError('');setMode(mode==='login'?'recovery':'login')}}>
          {mode==='login'?t('Forgot password?','पासवर्ड भूल गए?'):t('Back to sign in','लॉगिन पर वापस जाएँ')}</button>}
      </section>
    </main>
  }

  function grid(key:string,rows:Row[]){
    const filtered=matching(rows,search)
    const columns=[...new Set(rows.flatMap(row=>Object.keys(row)))].filter(field=>field!=='id' && field!=='payment_orders')
    const actions=['queue','cases','items'].includes(key)
    const open=(row:Row)=>run(async valid=>{
      if(key==='items'){
        await send('open',{scope,notice:row.id})
        if(valid())await load(valid,'work',scope)
      }else{
        setSearch('')
        const result=await send<Data>(key==='queue'?'booking':'case',{scope,reference:row.id})
        if(valid())setData({[key]:[row],...result})
      }
    })
    return <section className="panel" key={key} data-group={key}>
      <h3>{name(key)} <span>{filtered.length}</span></h3>
      {filtered.length===0?<p>{t('No matching entries.','कोई प्रविष्टि नहीं मिली।')}</p>:
        <div className="scroll"><table>
          <thead><tr>{columns.map(c=><th key={c}>{name(c)}</th>)}{actions && <th/>}</tr></thead>
          <tbody>{filtered.map((row,i)=><tr key={i}>{columns.map(c=><td key={c}>
            {typeof row[c]==='boolean'?(row[c]?t('Yes','हाँ'):t('No','नहीं')):row[c]??'—'}</td>)}
            {actions && <td><div className="inline">
              {key==='items' && <button disabled={busy} className="plain" onClick={()=>void run(async valid=>{
                await send('mark',{scope,notice:row.id,read:!row.read})
                if(valid())await load(valid,'inbox',scope,offset,category)
              })}>{row.read?t('Mark unread','अपठित करें'):t('Mark read','पढ़ा हुआ')}</button>}
              <button disabled={busy} onClick={()=>void open(row)}>{t('Open','खोलें')}</button>
            </div></td>}</tr>)}</tbody>
        </table></div>}
    </section>
  }

  const workstation=<p className="notice"><ShieldCheck size={18}/>{t('No workstation attestation • Signing disabled • Fresh 5-minute reauthentication required for signing.','वर्कस्टेशन सत्यापित नहीं है। हस्ताक्षर बंद हैं। हस्ताक्षर के लिए 5 मिनट के अंदर पुनः प्रमाणीकरण चाहिए।')}</p>
  const step=page==='work'?50:25
  return <main className={collapsed?'shell compact':'shell'}>
    <aside>
      <header>{!collapsed&&brand}<button className="plain" aria-label="Menu" onClick={()=>collapse(!collapsed)}><Menu/></button></header>
      <nav>{(Object.keys(pages) as Page[]).map(p=>{
        const Icon=pages[p]
        return <button key={p} id={p} title={name(p)} aria-label={name(p)} className={page===p?'chosen':''} disabled={busy||!site} onClick={()=>void go(p)}>
          <Icon size={20}/>{!collapsed&&name(p)}{p==='inbox'&&count!==undefined&&<b>{count}</b>}</button>
      })}</nav>
      {!collapsed && <footer>{badge}</footer>}
    </aside>
    <article>
      <header className="top">
        <Building2 size={22}/>
        <select aria-label="Branch" id="branch" value={scope} disabled={busy} onChange={e=>void go('work',e.target.value)}>
          <option value="" disabled>{t('Select a branch and role','शाखा और भूमिका चुनें')}</option>
          {user.options.map(s=><option key={s.scope} value={s.scope}>{s.name} / {s.branch} · {name(s.role)}</option>)}
        </select>
        <div className="spacer"/>
        {changeLanguage}
        <details><summary><UserRound size={18}/>{user.name}</summary>
          <div>{signout}</div>
        </details>
      </header>
      <div className="body">
        {status}
        {!site?<><h2>{t('Your workspaces','आपके कार्यक्षेत्र')}</h2>
          <div className="cards">{user.options.map(s=><button className="card" key={s.scope} data-role={s.role} disabled={busy} onClick={()=>void go('work',s.scope)}>
            <small>{name(s.role)}</small><strong>{s.branch}</strong><span>{s.name}</span>
            <span>{s.status} · {s.verified?t('Verified','सत्यापित'):t('Unverified','असत्यापित')}</span>
          </button>)}</div>
        </>:<>
          <div className="inline"><div><small>{name(site.role)} / {site.status} · {site.verified?t('Verified','सत्यापित'):t('Unverified','असत्यापित')}</small>
            <h2>{name(page)}</h2></div><div className="spacer"/>
            {page!=='settings'&&<label className="inline"><Search size={17}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder={t('Search this page','इस पेज पर खोजें')}/></label>}
            <button aria-label="Refresh" disabled={busy} onClick={()=>void go(page,scope,offset,category)}><RefreshCw size={17}/></button>
          </div>
          {(site.role==='PATHOLOGIST'||page==='settings')&&workstation}
          {page==='work'&&<Operations key={scope} data={data} busy={busy} hi={hi} role={site.role} call={(op,args,read)=>void run(async valid=>{
            if(op==='card'||op==='scanSample') setData(prev=>({...prev,scanned:[],card:[]}))
            if(op==='booking'||op==='gateway') setData(prev=>({...prev,subject:[],printJob:[],printStatus:[],incoming:[],machines:[],mappings:[],holds:[]}))
            if(op==='printAllowlist')setData(prev=>({...prev,printStatus:[]}))
            const retryable=['recordPayment','financeRefundRequest','correctionCreate','voidInvoice'].includes(op)
            const intent=retryable?JSON.stringify([scope,op,args]):''
            if(retryable&&!attempts.current.has(intent))attempts.current.set(intent,crypto.randomUUID())
            const result=await send<Data>(op,{scope,...args,...(retryable?{request_id:attempts.current.get(intent)}:{})})
            if(!valid())return
            if(read){setData(prev=>({...prev,...result}));setSearch('')}
            else {attempts.current.delete(intent);await load(valid,'work',scope,offset);if(valid())setNote(t('Operation confirmed','कार्य सफल'))}
          })}/>}
          {page==='settings'&&<section className="panel">
            <h3>{user.name}</h3><p>{user.email} · {site.branch} · {site.name}</p>
            <p>{badge} {t('For support, contact your laboratory administrator.','सहायता के लिए अपने प्रयोगशाला व्यवस्थापक से संपर्क करें।')}</p>
            <form key={scope+user.prefs.language} onSubmit={e=>{
              e.preventDefault()
              const entries=new FormData(e.currentTarget)
              const prefs=Object.fromEntries(Object.keys(user.prefs).map(k=>[k,k==='language'?entries.get(k):entries.has(k)]))
              void run(async valid=>{
                const fresh=await send<Preferences>('save',{scope,prefs})
                if(valid()){setUser({...user,prefs:fresh});setLanguage(fresh.language);setNote(t('Saved','सहेजा गया'))}
              })
            }}>
              <h3>{t('Notification preferences','सूचना प्राथमिकताएँ')}</h3>
              <div className="cards">{Object.entries(user.prefs).map(([key,value])=>key==='language'?
                <label key={key}>{name(key)}<select defaultValue={user.prefs.language} name={key}><option value="en">English</option><option value="hi">हिन्दी</option></select></label>:
                <label key={key} className="inline"><input type="checkbox" name={key} defaultChecked={value===true}/>{name(key)}</label>)}</div>
              <button disabled={busy}>{t('Save','सहेजें')}</button>
            </form>
            <div className="inline"><button className="plain" disabled={busy} id="renew" onClick={()=>void run(async valid=>{
              const fresh=await send<Identity>('rotate')
              if(!valid())return
              if(!selected(fresh,scope))throw 'denied'
              accept(fresh);setNote(t('Session renewed','सत्र नवीनीकृत'))
            })}>{t('Renew session','सत्र नवीनीकृत करें')}</button>{signout}</div>
          </section>}
          {page==='inbox'&&<select aria-label="Category" disabled={busy} value={category} onChange={e=>void go('inbox',scope,0,e.target.value)}>
            <option value="">{t('All categories','सभी श्रेणियाँ')}</option>
            {['booking','operations','appointments','consent','documents','reminders'].map(k=><option key={k} value={k}>{name(k)}</option>)}
          </select>}
          {data.catalogUnavailable&&<p>{t('Catalog unavailable for this branch.','शाखा की जाँच सूची उपलब्ध नहीं है।')}</p>}
          {Object.entries(data).map(([k,v])=>Array.isArray(v)&&!['printJob','subject','receipts','refundProofs'].includes(k)?grid(k,v):null)}
          {(page==='inbox'||Array.isArray(data.queue))&&<div className="inline">
            <button disabled={busy||!offset} onClick={()=>void go(page,scope,offset-step,category)}>{t('Previous','पिछला')}</button>
            <button disabled={busy||!(page==='inbox'?Number(data.total)>offset+step:Array.isArray(data.queue)&&data.queue.length===step)} onClick={()=>void go(page,scope,offset+step,category)}>{t('Next','अगला')}</button>
          </div>}
        </>}
      </div>
    </article>
  </main>
}

for(const type of ['copy','cut','dragstart','contextmenu']) document.addEventListener(type,event=>event.preventDefault())
createRoot(document.getElementById('root')!).render(<App/>)
