import { useMemo, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, Plus, Search, ShieldCheck } from 'lucide-react'
import { api, getToken } from '../lib/api'
import type { DebugSession, User } from '../lib/api'

const EMPTY_LIST: any[] = []

interface PageProps {
  sessions: DebugSession[]
  user: User | null
  onDeleted: () => void
  initialSessionId?: string
}

function PageHeader({ eyebrow, title, action }: { eyebrow: string; title: string; action?: import('react').ReactNode }) {
  return <div className="workspace-title"><div><span>{eyebrow}</span><h2>{title}</h2></div>{action}</div>
}

export function WorkspacePage({ page, sessions, user, onDeleted, initialSessionId }: PageProps & { page: string }) {
  if (page === 'Knowledge Base') return <KnowledgePage />
  if (page === 'Projects') return <ProjectsPage />
  if (page === 'Teams') return <TeamsPage sessions={sessions} />
  if (page === 'Environment') return <EnvironmentPage />
  if (page === 'Root Cause') return <RootCausePage sessions={sessions} initialSessionId={initialSessionId} />
  if (page === 'Reproduction Lab') return <ReproductionPage sessions={sessions} />
  if (page === 'Settings') return <SettingsPage user={user} onDeleted={onDeleted} />
  return null
}

function KnowledgePage() {
  const queryClient = useQueryClient()
  const entriesQuery = useQuery({ queryKey: ['knowledge'], queryFn: () => api<any[]>('/knowledge') })
  const entries = entriesQuery.data ?? EMPTY_LIST
  const [search, setSearch] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [message, setMessage] = useState('')
  const [form, setForm] = useState({
    title: '', category: 'Runtime errors', original_error: '', root_cause: '', solution: '', tags: '',
  })

  const filtered = useMemo(() => entries.filter(item =>
    `${item.title} ${item.original_error} ${item.solution}`.toLowerCase().includes(search.toLowerCase()),
  ), [entries, search])

  async function create(event: React.FormEvent) {
    event.preventDefault()
    try {
      await api('/knowledge', {
        method: 'POST',
        body: JSON.stringify({ ...form, tags: form.tags.split(',').map(tag => tag.trim()).filter(Boolean) }),
      })
      setForm({ title: '', category: 'Runtime errors', original_error: '', root_cause: '', solution: '', tags: '' })
      setShowForm(false)
      setMessage('')
      await queryClient.invalidateQueries({ queryKey: ['knowledge'] })
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Unable to save entry') }
  }

  return <section className="panel workspace-panel">
    <PageHeader eyebrow="Engineering memory" title="Knowledge base" action={
      <button className="button primary" onClick={() => setShowForm(value => !value)}><Plus size={16} /> Add resolution</button>
    } />
    {(message || entriesQuery.error) && <div className="dashboard-error">{message || entriesQuery.error?.message}</div>}
    {showForm && <form className="workspace-form" onSubmit={create}>
      <div className="form-row">
        <label>Title<input required value={form.title} onChange={event => setForm({ ...form, title: event.target.value })} /></label>
        <label>Category<input required value={form.category} onChange={event => setForm({ ...form, category: event.target.value })} /></label>
      </div>
      <label>Original error<textarea required rows={2} value={form.original_error} onChange={event => setForm({ ...form, original_error: event.target.value })} /></label>
      <label>Root cause<textarea required rows={2} value={form.root_cause} onChange={event => setForm({ ...form, root_cause: event.target.value })} /></label>
      <label>Solution<textarea required rows={3} value={form.solution} onChange={event => setForm({ ...form, solution: event.target.value })} /></label>
      <label>Tags, comma separated<input value={form.tags} onChange={event => setForm({ ...form, tags: event.target.value })} /></label>
      <button className="button primary">Save resolution</button>
    </form>}
    <label className="workspace-search"><Search size={16} /><input placeholder="Search title, error or solution" value={search} onChange={event => setSearch(event.target.value)} /></label>
    {filtered.length ? <div className="knowledge-list">{filtered.map(item => <article key={item.id}>
      <div><span className="status-badge">{item.category}</span>{item.verified && <span className="verified-label"><ShieldCheck size={13} /> Verified</span>}</div>
      <h3>{item.title}</h3><p><b>Root cause:</b> {item.root_cause}</p><p><b>Solution:</b> {item.solution}</p>
      {item.tags?.length > 0 && <small>{item.tags.join(' · ')}</small>}
    </article>)}</div> : <div className="empty-sessions"><strong>No knowledge records yet</strong><p>Save a confirmed resolution so your team can find it later.</p></div>}
  </section>
}

function ProjectsPage() {
  const queryClient = useQueryClient()
  const projectsQuery = useQuery({ queryKey: ['projects'], queryFn: () => api<any[]>('/projects') })
  const projects = projectsQuery.data ?? EMPTY_LIST
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [language, setLanguage] = useState('Python')
  async function create(event: React.FormEvent) {
    event.preventDefault()
    try {
      await api('/projects', { method: 'POST', body: JSON.stringify({ name, language }) })
      setName('')
      await queryClient.invalidateQueries({ queryKey: ['projects'] })
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'Unable to create project') }
  }
  return <section className="panel workspace-panel">
    <PageHeader eyebrow="Workspace" title="Projects" />
    {(error || projectsQuery.error) && <div className="dashboard-error">{error || projectsQuery.error?.message}</div>}
    <form className="workspace-inline-form" onSubmit={create}>
      <input required value={name} onChange={event => setName(event.target.value)} placeholder="New project name" />
      <select value={language} onChange={event => setLanguage(event.target.value)}><option>Python</option><option>JavaScript</option><option>TypeScript</option><option>Node.js</option></select>
      <button className="button primary"><Plus size={16} /> Add project</button>
    </form>
    <div className="project-list">{projects.map(project => <article key={project.id}>
      <div className="language-icon">{project.language.slice(0, 2).toUpperCase()}</div>
      <div><strong>{project.name}</strong><small>{project.language}</small></div>
      <button className="button ghost" onClick={async () => {
        await api(`/projects/${project.id}`, { method: 'DELETE' })
        await queryClient.invalidateQueries({ queryKey: ['projects'] })
      }}>Delete</button>
    </article>)}</div>
    {!projects.length && <div className="empty-sessions"><strong>No projects yet</strong><p>Create a project to group debugging work.</p></div>}
  </section>
}

function TeamsPage({ sessions }: { sessions: DebugSession[] }) {
  const queryClient = useQueryClient()
  const organizationsQuery = useQuery({ queryKey: ['organizations'], queryFn: () => api<any[]>('/organizations') })
  const organizations = organizationsQuery.data ?? EMPTY_LIST
  const [selectedOrganizationId, setSelectedOrganizationId] = useState('')
  const selectedId = selectedOrganizationId || organizations[0]?.id || ''
  const membersQuery = useQuery({
    queryKey: ['organization-members', selectedId],
    queryFn: () => api<any[]>(`/organizations/${selectedId}/members`),
    enabled: Boolean(selectedId),
  })
  const members = membersQuery.data ?? EMPTY_LIST
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [sessionId, setSessionId] = useState('')
  const [message, setMessage] = useState('')
  async function create(event: React.FormEvent) {
    event.preventDefault()
    try {
      await api('/organizations', { method: 'POST', body: JSON.stringify({ name }) })
      setName('')
      await queryClient.invalidateQueries({ queryKey: ['organizations'] })
    } catch (caught) { setMessage(caught instanceof Error ? caught.message : 'Unable to create team') }
  }
  async function addMember(event: React.FormEvent) {
    event.preventDefault()
    try {
      await api(`/organizations/${selectedId}/members`, { method: 'POST', body: JSON.stringify({ email }) })
      setEmail('')
      await queryClient.invalidateQueries({ queryKey: ['organization-members', selectedId] })
    } catch (caught) { setMessage(caught instanceof Error ? caught.message : 'Unable to add member') }
  }
  async function shareSession() {
    try {
      await api(`/sessions/${sessionId}/share?organization_id=${encodeURIComponent(selectedId)}`, { method: 'POST' })
      setMessage('Investigation shared with this team.')
    } catch (caught) { setMessage(caught instanceof Error ? caught.message : 'Unable to share investigation') }
  }
  return <section className="panel workspace-panel">
    <PageHeader eyebrow="Collaboration" title="Teams & sharing" />
    {(message || organizationsQuery.error || membersQuery.error) && (
      <div className="dashboard-error">
        {message || organizationsQuery.error?.message || membersQuery.error?.message}
      </div>
    )}
    <form className="workspace-inline-form" onSubmit={create}>
      <input required value={name} onChange={event => setName(event.target.value)} placeholder="New organization name" />
      <button className="button primary"><Plus size={16} /> Create team</button>
    </form>
    {organizations.length > 0 && <>
      <label className="workspace-label">Selected team<select value={selectedId} onChange={event => setSelectedOrganizationId(event.target.value)}>
        {organizations.map(item => <option value={item.id} key={item.id}>{item.name} — {item.role}</option>)}
      </select></label>
      <form className="workspace-inline-form" onSubmit={addMember}>
        <input required type="email" value={email} onChange={event => setEmail(event.target.value)} placeholder="Registered user's email" />
        <button className="button secondary">Add existing user</button>
      </form>
      <div className="project-list">{members.map(member => <article key={member.user_id}>
        <div className="avatar">{member.name.slice(0, 1).toUpperCase()}</div><div><strong>{member.name}</strong><small>{member.email} · {member.role}</small></div>
      </article>)}</div>
      <div className="share-session">
        <label>Share one of your investigations<select value={sessionId} onChange={event => setSessionId(event.target.value)}>
          <option value="">Select a session</option>{sessions.filter(item => !item.organization_id).map(item => <option value={item.id} key={item.id}>{item.title}</option>)}
        </select></label>
        <button className="button secondary" disabled={!sessionId} onClick={() => void shareSession()}>Share with team</button>
      </div>
    </>}
    {!organizations.length && <div className="empty-sessions"><strong>No teams yet</strong><p>Create an organization to share investigations.</p></div>}
  </section>
}

function EnvironmentPage() {
  const [language, setLanguage] = useState('Python')
  const [fileName, setFileName] = useState('requirements.txt')
  const [content, setContent] = useState('')
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState('')
  async function analyze() {
    setError('')
    try {
      setResult(await api('/environment/analyze', {
        method: 'POST',
        body: JSON.stringify({ language, manifest_name: fileName, content }),
      }))
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'Analysis failed') }
  }
  async function readFile(file?: File) {
    if (!file) return
    if (file.size > 2_000_000) { setError('Manifest must be smaller than 2 MB.'); return }
    setFileName(file.name)
    setContent(await file.text())
  }
  return <section className="panel workspace-panel">
    <PageHeader eyebrow="Dependency intelligence" title="Environment analysis" />
    <p className="workspace-description">Only analyze manifests you choose. Do not paste credentials or secrets.</p>
    <div className="form-row">
      <label>Project language<select value={language} onChange={event => setLanguage(event.target.value)}><option>Python</option><option>JavaScript</option><option>TypeScript</option><option>Node.js</option></select></label>
      <label>Manifest file<input type="file" accept=".txt,.toml,.json" onChange={event => void readFile(event.target.files?.[0])} /></label>
    </div>
    <label className="workspace-label">Manifest content<textarea rows={10} value={content} onChange={event => setContent(event.target.value)} placeholder="Paste requirements.txt, pyproject.toml or package.json content" /></label>
    {error && <div className="dashboard-error">{error}</div>}
    <button className="button primary" disabled={!content.trim()} onClick={() => void analyze()}>Analyze dependencies</button>
    {result && <div className="manifest-results"><h3>Recognized dependencies ({result.dependencies.length})</h3>
      {result.dependencies.map((item: any, index: number) => <div key={`${item.name}-${index}`}><code>{item.name}</code><span>{item.version}</span><small>{item.section}</small></div>)}
      {result.warnings.map((warning: string) => <p key={warning} className="warning-copy">{warning}</p>)}
      <p className="workspace-description">No version conflict is reported unless it can be confirmed from supplied metadata.</p>
    </div>}
  </section>
}

function RootCausePage({ sessions, initialSessionId }: { sessions: DebugSession[]; initialSessionId?: string }) {
  const [selectedSessionId, setSelectedSessionId] = useState(initialSessionId || '')
  const sessionId = selectedSessionId || sessions[0]?.id || ''
  const [data, setData] = useState<any>(null)
  const [error, setError] = useState('')
  async function analyze() {
    const item = sessions.find(session => session.id === sessionId)
    if (!item) return
    setError('')
    try {
      const body = JSON.stringify({ error_text: item.error_text, stack_trace: item.stack_trace })
      const [root, similar, explain] = await Promise.all([
        api<any>('/analysis/root-cause', { method: 'POST', body }),
        api<any>('/analysis/similar-errors', { method: 'POST', body }),
        api<any>('/analysis/explain', { method: 'POST', body }),
      ])
      const ai = await api<any>('/ai/explain', {
        method: 'POST',
        body: JSON.stringify({ observed_error: item.error_text, context: item.stack_trace || '' }),
      })
      setData({ root, similar, explain, ai })
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'Analysis failed') }
  }
  return <section className="panel workspace-panel">
    <PageHeader eyebrow="Explainable analysis" title="Root cause investigation" />
    <label className="workspace-label">Debug session<select value={sessionId} onChange={event => setSelectedSessionId(event.target.value)}>
      {sessions.map(item => <option key={item.id} value={item.id}>{item.title} — {item.project_name}</option>)}
    </select></label>
    <button className="button primary" disabled={!sessionId} onClick={() => void analyze()}>Analyze evidence</button>
    {error && <div className="dashboard-error">{error}</div>}
    {data && <div className="analysis-results">
      <article><span>Category</span><h3>{data.root.category}</h3></article>
      <article><span>Leading explanation</span><h3>{data.explain.summary}</h3><p>{data.explain.observed}</p><p><b>Hypothesis:</b> {data.explain.hypothesis}</p></article>
      <article><span>Root-cause candidates</span>{data.root.candidates.map((candidate: any) => <p key={candidate.title}><b>{candidate.title}</b><small>{Math.round(candidate.confidence * 100)} heuristic score — not a probability</small>{candidate.evidence.map((evidence: string) => <small key={evidence}>• {evidence}</small>)}</p>)}</article>
      <article><span>Similar personal/team records</span>{data.similar.matches.length ? data.similar.matches.map((match: any) => <p key={match.session_id}>{match.title}<small>{match.similarity_score} TF-IDF similarity · {match.verified ? 'verified' : 'unverified'}</small></p>) : <p>No similar sessions found yet.</p>}</article>
      <article><span>Feature attribution</span>{data.explain.feature_contributions.map((item: any) => <p key={item.feature}><code>{item.feature}</code><small>Supports {item.supports_category} · score {item.contribution_score}</small></p>)}</article>
      <article><span>AI assistant</span>{data.ai.enabled ? <p>{data.ai.explanation}</p> : <p>{data.ai.message}</p>}</article>
      <p className="workspace-description">Similar search uses TF-IDF cosine, not a sentence embedding model. All suggested causes are hypotheses.</p>
    </div>}
    {!sessions.length && <div className="empty-sessions"><strong>No sessions to analyze</strong><p>Create an investigation first.</p></div>}
  </section>
}

function ReproductionPage({ sessions }: { sessions: DebugSession[] }) {
  const [selectedSessionId, setSelectedSessionId] = useState('')
  const sessionId = selectedSessionId || sessions[0]?.id || ''
  const [steps, setSteps] = useState('')
  const [command, setCommand] = useState('')
  const [job, setJob] = useState<any>(null)
  const [error, setError] = useState('')
  async function create(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    try {
      const result = await api<any>('/reproduction/create', {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, reproduction_steps: steps, test_command: command }),
      })
      setJob(result)
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'Unable to create report') }
  }
  async function download() {
    if (!job) return
    const response = await fetch(`/api/v1/reproduction/${job.id}/report`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    })
    if (!response.ok) { setError('Unable to download report'); return }
    const blob = await response.blob()
    const href = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = href
    anchor.download = `devreplay-${job.id}.md`
    anchor.click()
    URL.revokeObjectURL(href)
  }
  return <section className="panel workspace-panel">
    <PageHeader eyebrow="Reproducibility" title="Reproduction lab" />
    <p className="workspace-description">Prepare a sanitized, downloadable report. Commands are never run by DevReplay.</p>
    <form className="workspace-form" onSubmit={create}>
      <label>Debug session<select value={sessionId} onChange={event => setSelectedSessionId(event.target.value)}>{sessions.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
      <label>Reproduction steps<textarea required minLength={3} rows={4} value={steps} onChange={event => setSteps(event.target.value)} /></label>
      <label>Suggested test command<input value={command} onChange={event => setCommand(event.target.value)} placeholder="pytest / npm test" /></label>
      <button className="button primary" disabled={!sessionId}>Generate report package</button>
    </form>
    {error && <div className="dashboard-error">{error}</div>}
    {job && <div className="report-ready"><ShieldCheck /><div><strong>Reproduction report ready</strong><small>Instructions only — no command executed.</small></div><button className="button secondary" onClick={() => void download()}><Download size={15} /> Download</button></div>}
  </section>
}

function SettingsPage({ user, onDeleted }: { user: User | null; onDeleted: () => void }) {
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  async function exportData() {
    try {
      const data = await api<any>('/auth/export')
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = 'devreplay-data-export.json'
      anchor.click()
      URL.revokeObjectURL(url)
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'Export failed') }
  }
  async function deleteAccount() {
    setError('')
    try {
      await api('/auth/me', { method: 'DELETE', body: JSON.stringify({ password }) })
      onDeleted()
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'Account deletion failed') }
  }
  return <section className="panel workspace-panel">
    <PageHeader eyebrow="Account" title="Settings & privacy" />
    <article className="settings-card"><h3>Profile</h3><p>{user?.name}</p><small>{user?.email}</small></article>
    <article className="settings-card"><h3>Your data</h3><p>Export your personal debugging records or permanently delete this account and its owned records.</p>
      <button className="button secondary" onClick={() => void exportData()}><Download size={15} /> Export my data</button>
    </article>
    <article className="settings-card danger-zone"><h3>Delete account</h3><p>Deletion is permanent. Confirm your password to continue.</p>
      <div className="workspace-inline-form"><input type="password" value={password} onChange={event => setPassword(event.target.value)} placeholder="Current password" /><button className="button danger" disabled={!password} onClick={() => void deleteAccount()}>Delete account</button></div>
    </article>
    {error && <div className="dashboard-error">{error}</div>}
  </section>
}
