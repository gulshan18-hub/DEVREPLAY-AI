import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Activity, BarChart3, Braces, Bug, ChevronRight, Database, FolderKanban, History, LogOut, Menu, Plus, Search, Settings, ShieldCheck, Users, X } from 'lucide-react'
import { api, clearSession } from '../lib/api'
import type { DebugSession, User } from '../lib/api'
import { WorkspacePage } from './WorkspacePages'

interface Props {
  onLogout: () => void
}

export function Dashboard({ onLogout }: Props) {
  const queryClient = useQueryClient()
  const userQuery = useQuery({ queryKey: ['user'], queryFn: () => api<User>('/auth/me') })
  const sessionsQuery = useQuery({ queryKey: ['sessions'], queryFn: () => api<DebugSession[]>('/sessions') })
  const analyticsQuery = useQuery({ queryKey: ['analytics'], queryFn: () => api<any>('/analytics/overview') })
  const user = userQuery.data ?? null
  const sessions = sessionsQuery.data ?? []
  const analytics = analyticsQuery.data ?? null
  const [open, setOpen] = useState(false)
  const [newSession, setNewSession] = useState(false)
  const [activePage, setActivePage] = useState('Overview')
  const [selectedSessionId, setSelectedSessionId] = useState('')
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [form, setForm] = useState({ project_name: '', title: '', language: 'Python', error_text: '', stack_trace: '', environment: '' })

  async function submitSession(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    try {
      await api('/sessions', { method: 'POST', body: JSON.stringify(form) })
      setForm({ project_name: '', title: '', language: 'Python', error_text: '', stack_trace: '', environment: '' })
      setNewSession(false)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['sessions'] }),
        queryClient.invalidateQueries({ queryKey: ['analytics'] }),
      ])
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to create session')
    }
  }

  async function logout() {
    const refreshToken = localStorage.getItem('devreplay_refresh')
    try {
      await api('/auth/logout', {
        method: 'POST',
        body: JSON.stringify({ refresh_token: refreshToken }),
      })
    } finally {
    clearSession()
    onLogout()
    }
  }

  const filtered = sessions.filter(item => item.title.toLowerCase().includes(search.toLowerCase()))
  const navigate = (page: string) => {
    setActivePage(page)
    setOpen(false)
    setError('')
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${open ? 'mobile-open' : ''}`}>
        <div className="sidebar-brand"><span className="brand-mark"><Braces size={18} /></span><strong>DevReplay</strong><b>AI</b></div>
        <button className="sidebar-close" onClick={() => setOpen(false)}><X /></button>
        <nav>
          <span className="nav-section">Workspace</span>
          <button className={`nav-item ${activePage === 'Overview' ? 'active' : ''}`} onClick={() => navigate('Overview')}><Activity size={17} /> Overview</button>
          <button className={`nav-item ${activePage === 'Debug Sessions' ? 'active' : ''}`} onClick={() => navigate('Debug Sessions')}><Bug size={17} /> Debug Sessions <em>{sessions.length}</em></button>
          <button className={`nav-item ${activePage === 'Projects' ? 'active' : ''}`} onClick={() => navigate('Projects')}><FolderKanban size={17} /> Projects</button>
          <button className={`nav-item ${activePage === 'Teams' ? 'active' : ''}`} onClick={() => navigate('Teams')}><Users size={17} /> Teams</button>
          <button className={`nav-item ${activePage === 'Knowledge Base' ? 'active' : ''}`} onClick={() => navigate('Knowledge Base')}><Database size={17} /> Knowledge Base</button>
          <span className="nav-section">Intelligence</span>
          <button className={`nav-item ${activePage === 'Root Cause' ? 'active' : ''}`} onClick={() => navigate('Root Cause')}><ShieldCheck size={17} /> Root Cause</button>
          <button className={`nav-item ${activePage === 'Environment' ? 'active' : ''}`} onClick={() => navigate('Environment')}><History size={17} /> Environment</button>
          <button className={`nav-item ${activePage === 'Reproduction Lab' ? 'active' : ''}`} onClick={() => navigate('Reproduction Lab')}><Bug size={17} /> Reproduction Lab</button>
          <button className={`nav-item ${activePage === 'Analytics' ? 'active' : ''}`} onClick={() => navigate('Analytics')}><BarChart3 size={17} /> Analytics</button>
          <span className="nav-section">Account</span>
          <button className={`nav-item ${activePage === 'Settings' ? 'active' : ''}`} onClick={() => navigate('Settings')}><Settings size={17} /> Settings</button>
        </nav>
        <div className="sidebar-user">
          <div className="avatar">{user?.name?.charAt(0).toUpperCase() || 'U'}</div>
          <div><strong>{user?.name || 'User'}</strong><small>{user?.email}</small></div>
          <button onClick={logout} title="Log out"><LogOut size={15} /></button>
        </div>
      </aside>

      <main className="dashboard">
        <header className="dashboard-header">
          <button className="menu-button" onClick={() => setOpen(true)}><Menu /></button>
          <div>
            <span>Workspace / {activePage}</span>
            <h1>{activePage === 'Overview' ? `Good to see you, ${user?.name?.split(' ')[0] || 'developer'}` : activePage}</h1>
          </div>
          {(activePage === 'Overview' || activePage === 'Debug Sessions') && <button className="button primary" onClick={() => setNewSession(true)}><Plus size={16} /> New investigation</button>}
        </header>

        {(error || userQuery.error || sessionsQuery.error || analyticsQuery.error) && (
          <div className="dashboard-error">
            {error || [userQuery.error, sessionsQuery.error, analyticsQuery.error].find(Boolean)?.message || 'Unable to load workspace'}
          </div>
        )}

        {(activePage === 'Overview' || activePage === 'Analytics') && <section className="metric-grid">
          <article><div className="metric-icon blue"><Bug /></div><div><span>Total sessions</span><strong>{analytics?.total_sessions ?? 0}</strong></div></article>
          <article><div className="metric-icon amber"><Activity /></div><div><span>Open investigations</span><strong>{analytics?.open_investigations ?? 0}</strong></div></article>
          <article><div className="metric-icon green"><ShieldCheck /></div><div><span>Resolved</span><strong>{analytics?.resolved_investigations ?? 0}</strong></div></article>
          <article><div className="metric-icon violet"><Database /></div><div><span>Verified fixes</span><strong>{analytics?.verified_fixes ?? 0}</strong></div></article>
        </section>}

        {(activePage === 'Overview' || activePage === 'Analytics') && <section className="dashboard-grid">
          <article className="panel activity-panel">
            <div className="panel-heading"><div><span>Activity</span><h2>Weekly debugging activity</h2></div><small>Last 7 days</small></div>
            {analytics?.weekly_activity?.some((day: any) => day.sessions > 0) ? (
              <div className="bar-chart">
                {analytics.weekly_activity.map((day: any) => (
                  <div key={day.date}><span style={{ height: `${Math.max(12, day.sessions * 30)}px` }} /><small>{day.date.slice(5)}</small></div>
                ))}
              </div>
            ) : (
              <div className="empty-chart"><div className="empty-icon"><BarChart3 /></div><strong>No activity yet</strong><p>Create your first investigation to begin tracking progress.</p></div>
            )}
          </article>
          <article className="panel category-panel">
            <div className="panel-heading"><div><span>Distribution</span><h2>Error categories</h2></div></div>
            {analytics?.category_distribution?.length ? (
              <div className="category-list">
                {analytics.category_distribution.map((item: any) => <div key={item.category}><span>{item.category}</span><b>{item.count}</b></div>)}
              </div>
            ) : <div className="empty-category"><span>No classifications</span><p>Categories appear after analysis.</p></div>}
          </article>
        </section>}

        {(activePage === 'Overview' || activePage === 'Debug Sessions') && <section className="panel sessions-panel">
          <div className="panel-heading sessions-heading">
            <div><span>Investigations</span><h2>Recent debug sessions</h2></div>
            <div className="session-tools"><label><Search size={15} /><input value={search} onChange={event => setSearch(event.target.value)} placeholder="Search sessions" /></label></div>
          </div>
          {filtered.length ? (
            <div className="session-table">
              {filtered.map(item => (
                <div className="session-row" key={item.id} role="button" tabIndex={0} onClick={() => { setSelectedSessionId(item.id); navigate('Root Cause') }} onKeyDown={event => { if (event.key === 'Enter') { setSelectedSessionId(item.id); navigate('Root Cause') } }}>
                  <div className={`language-icon ${item.language.toLowerCase()}`}>{item.language === 'JavaScript' || item.language === 'TypeScript' ? 'JS' : 'PY'}</div>
                  <div className="session-name"><strong>{item.title}</strong><small>{item.project_name} · {item.category}</small></div>
                  <span className={`status-badge ${item.status}`}>{item.status}</span>
                  <small>{new Date(item.created_at).toLocaleDateString()}</small>
                  <ChevronRight size={16} />
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-sessions"><div className="empty-icon"><Bug /></div><strong>No debug sessions found</strong><p>Paste an error to create your first investigation.</p><button className="button secondary" onClick={() => setNewSession(true)}>Create investigation</button></div>
          )}
        </section>}

        {!['Overview', 'Debug Sessions', 'Analytics'].includes(activePage) && (
          <WorkspacePage page={activePage} sessions={sessions} user={user} onDeleted={() => { clearSession(); onLogout() }} initialSessionId={selectedSessionId} />
        )}
      </main>

      {newSession && (
        <div className="modal-backdrop" onMouseDown={() => setNewSession(false)}>
          <div className="modal" onMouseDown={event => event.stopPropagation()}>
            <div className="modal-heading"><div><span>New investigation</span><h2>Capture a debugging session</h2></div><button onClick={() => setNewSession(false)}><X /></button></div>
            <form onSubmit={submitSession}>
              <div className="form-row">
                <label>Project name<input required value={form.project_name} onChange={event => setForm({ ...form, project_name: event.target.value })} placeholder="payments-api" /></label>
                <label>Language<select value={form.language} onChange={event => setForm({ ...form, language: event.target.value })}><option>Python</option><option>JavaScript</option><option>TypeScript</option><option>Node.js</option></select></label>
              </div>
              <label>Error title<input required value={form.title} onChange={event => setForm({ ...form, title: event.target.value })} placeholder="Module import failure in billing service" /></label>
              <label>Error message<textarea required rows={4} value={form.error_text} onChange={event => setForm({ ...form, error_text: event.target.value })} placeholder="Paste the error message or traceback..." /></label>
              <label>Stack trace <small>optional</small><textarea rows={4} value={form.stack_trace} onChange={event => setForm({ ...form, stack_trace: event.target.value })} placeholder="Traceback or stack frames" /></label>
              <div className="modal-actions"><button type="button" className="button ghost" onClick={() => setNewSession(false)}>Cancel</button><button className="button primary">Analyze and create</button></div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
