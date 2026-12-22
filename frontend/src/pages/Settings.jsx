import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Database, Moon, Sun } from 'lucide-react'
import { ErrorState, Field, Heading, notify, Panel, Result, Submit } from '../components/common/UI'
import { get } from '../services/api'
import { changePassword } from '../services/authService'
import { useSession } from '../stores/session'

export default function Settings({ user }) {
  const [busy, setBusy] = useState(false)
  const { theme, toggleTheme, setToken } = useSession()
  const state = useQuery({ queryKey: ['system-status'], queryFn: () => get('/system/status') })
  const connection = useMutation({ mutationFn: () => get('/system/ai-status', { verify: true }) })
  return <><Heading title="Settings" description="Manage your account, appearance and integration settings." />
    <div className="split equal"><Panel title="User profile">
      <dl className="properties"><dt>Username</dt><dd>{user.username}</dd><dt>Email</dt><dd>{user.email}</dd><dt>Role</dt><dd>{user.role}</dd></dl>
    </Panel><Panel title="Appearance"><button className="button" onClick={toggleTheme}>
      {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />} Switch to {theme === 'dark' ? 'light' : 'dark'} mode</button>
    </Panel></div>
    <div className="split equal"><Panel title="Change password"><form className="stack" onSubmit={async (event) => {
      event.preventDefault(); const form = event.currentTarget
      setBusy(true)
      const result = await notify(() => changePassword(Object.fromEntries(new FormData(form))), 'Password updated')
      if (result) { setToken(result.access_token); form.reset() }
      setBusy(false)
    }}><Field title="Current password"><input type="password" name="current_password" autoComplete="current-password" required /></Field>
      <Field title="New password"><input type="password" name="new_password" minLength={10} autoComplete="new-password" required /></Field>
      <Submit busy={busy}>Update password</Submit></form></Panel>
      <Panel title="System status" action={<Database size={19} className="positive" />}><Result query={state}>{(data) => <>
        <dl className="properties"><dt>API</dt><dd>{data.api.status}</dd><dt>Database</dt><dd>{data.database.engine} · {data.database.connected ? 'connected' : 'disconnected'}</dd>
          <dt>Gemini setup</dt><dd>{data.ai.configured ? 'Configured' : 'Not configured'}</dd><dt>Gemini model</dt><dd>{data.ai.model || '—'}</dd>
          <dt>Business tools</dt><dd>{data.ai.business_data_enabled ? 'Enabled' : 'Disabled'}</dd>
          <dt>Timezone</dt><dd>{data.timezone}</dd><dt>Currency</dt><dd>{data.currency}</dd><dt>Application version</dt><dd>{data.version}</dd>
          <dt>Gemini connection</dt><dd>{connection.data ? 'Verified' : 'Not verified'}</dd>
        </dl>
        {user.role === 'admin' && <button className="button" disabled={!data.ai.configured || connection.isPending}
          onClick={() => connection.mutate()}>{connection.isPending ? 'Checking connection…' : 'Check Gemini connection'}</button>}
        {connection.isError && <ErrorState error={connection.error} />}
      </>}</Result></Panel>
    </div>
  </>
}
