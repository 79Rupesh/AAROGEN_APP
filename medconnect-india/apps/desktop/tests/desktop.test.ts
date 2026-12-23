import {describe,it,expect} from 'vitest'
import {message,matching,selected,type Identity} from '../src/services'
import {label} from '../src/localization'
import config from '../src-tauri/tauri.conf.json'
import packageInfo from '../package.json'
import grant from '../src-tauri/capabilities/main.json'

describe('Desktop trust boundary',()=>{
  it('restricts the main window to local dispatch and lock',()=>{
    expect(grant.permissions).toEqual(['allow-dispatch','allow-lock'])
    expect(grant.windows).toEqual(['main'])
    expect(grant).not.toHaveProperty('remote')
    expect(config.app.security.capabilities).toEqual([grant.identifier])
    expect(config.app.security.csp).toContain("default-src 'none'")
    expect(config.app.security.csp).not.toMatch(/unsafe-|https:|\*/)
    expect(config.bundle.windows.nsis.installMode).toBe('currentUser')
  })
  it('discards stale workspaces',()=>{
    const identity={options:[{scope:'lab/one/OWNER'}]} as Identity
    expect(selected(identity,'lab/one/OWNER')).toBeTruthy()
    expect(selected(identity,'lab/two/OWNER')).toBeUndefined()
    expect(selected(identity,'other/one/OWNER')).toBeUndefined()
    expect(selected(identity,'lab/one/TECHNICIAN')).toBeUndefined()
  })
  it('only searches the current result page and omits internal IDs',()=>{
    expect(matching([{id:'secret',status:'active'}],'secret')).toEqual([])
    expect(matching([{status:'active'}],'Active')).toHaveLength(1)
  })
  it('renders localized safe offline and error messages without server text',()=>{
    expect(message('offline','en')).toContain('Offline')
    expect(message('offline','hi')).toContain('ऑफ़लाइन')
    expect(message('arbitrary payload','en')).not.toContain('payload')
    expect(label('inbox','hi')).toBe('सूचनाएँ')
    expect(label('inbox','en')).toBe('Inbox')
  })
  it('matches the badge version to the Tauri package and checks strict CSP',()=>{
    expect(config.version).toBe(packageInfo.version)
    expect(config.version).toBe('0.4.8')
    expect(config.app.security.csp).not.toContain('unsafe-inline')
  })
})
