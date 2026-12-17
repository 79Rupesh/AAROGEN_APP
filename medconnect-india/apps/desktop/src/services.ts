import { invoke } from '@tauri-apps/api/core'

export type Language = 'en' | 'hi'
export type Preferences = Record<'operations' | 'booking' | 'appointments' | 'reminders' | 'push' | 'sms' | 'email', boolean> & {language: Language}
export type Site = { scope:string; role:string; name:string; branch:string; status:string; verified:boolean }
export type Identity = { name:string; email:string; options:Site[]; prefs:Preferences; expires:number; challenge?:boolean }
export type Row = Record<string,string | number | boolean | null>
export type Data = Record<string, Row[] | number | boolean>
export type Page = 'work' | 'inbox' | 'settings'
export function send<T>(op:string, fields:Record<string,unknown> = {}) {
  return invoke<T>('dispatch', {action:{...fields, op}})
}
export const endSession = () => invoke<void>('lock')
export function selected(identity:Identity, scope:string) {
  return identity.options.find(item=>item.scope===scope)
}
export function matching(rows:Row[], query:string) {
  const term=query.trim().toLocaleLowerCase()
  return rows.filter(row=>Object.entries(row).some(([key,value])=>key!=='id' && value!=null && String(value).toLocaleLowerCase().includes(term)))
}
export function message(error:unknown, language:Language) {
  const messages:Record<string,string[]> = {
    session:['Session ended or credentials rejected. Sign in again.', 'सत्र समाप्त या लॉगिन अस्वीकृत। फिर लॉगिन करें।'],
    denied:['Access denied. Check your assignment and MFA.', 'प्रवेश अस्वीकृत। शाखा और MFA की जाँच करें।'],
    offline:['Offline • Test server unavailable. Access is locked.', 'ऑफ़लाइन • टेस्ट सर्वर उपलब्ध नहीं है। प्रवेश बंद है।'],
    input:['Check the details and retry.', 'विवरण जाँचकर फिर कोशिश करें।'],
    limit:['Too many requests. Please wait.', 'कुछ देर बाद कोशिश करें।'],
    logout:['Locked locally. Server logout could not be confirmed.', 'ऐप लॉक है। सर्वर से लॉगआउट की पुष्टि नहीं हुई।'],
    invalid:['Cannot confirm access. Sign in again.', 'प्रवेश की पुष्टि नहीं हुई। फिर लॉगिन करें।']
  }
  const key=typeof error==='string' && Object.hasOwn(messages,error) ? error:'invalid'
  return messages[key][language==='hi'?1:0]
}
