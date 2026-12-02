import { ArrowRight, Braces, CheckCircle2, Database, Network, Play, Search, ShieldCheck } from 'lucide-react'

interface Props {
  onStart: () => void
  onDemo: () => void
}

export function Landing({ onStart, onDemo }: Props) {
  return (
    <div className="landing">
      <nav className="nav">
        <button className="brand" onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}>
          <span className="brand-mark"><Braces size={19} /></span>
          DevReplay <b>AI</b>
        </button>
        <div className="nav-links">
          <a href="#workflow">How it works</a>
          <a href="#features">Features</a>
          <a href="#security">Security</a>
        </div>
        <button className="button ghost" onClick={onStart}>Sign in</button>
      </nav>

      <main>
        <section className="hero-section">
          <div className="hero-copy">
            <div className="eyebrow"><span /> Developer debugging intelligence</div>
            <h1>Debugging shouldn&apos;t consume your <span>engineering time.</span></h1>
            <p>DevReplay AI transforms software errors into reproducible investigations, explainable root causes and reusable engineering knowledge.</p>
            <div className="hero-actions">
              <button className="button primary" onClick={onStart}>Start debugging <ArrowRight size={16} /></button>
              <button className="button secondary" onClick={onDemo}><Play size={16} /> Explore demo</button>
            </div>
            <div className="trust-row">
              <span><CheckCircle2 size={14} /> Rule-based analysis</span>
              <span><ShieldCheck size={14} /> Secret redaction</span>
            </div>
          </div>

          <div className="product-preview" id="demo">
            <div className="preview-topbar">
              <div className="window-dots"><i /><i /><i /></div>
              <span>investigation / payment-api</span>
              <span className="live-pill">Analyzed</span>
            </div>
            <div className="preview-body">
              <aside className="preview-sidebar">
                <div className="mini-brand"><Braces size={15} /></div>
                {[Search, Network, Database].map((Icon, index) => <span key={index}><Icon size={15} /></span>)}
              </aside>
              <div className="preview-main">
                <div className="preview-heading">
                  <div><small>DEBUG SESSION DR-1042</small><h3>ModuleNotFoundError: payments</h3></div>
                  <span className="status-open">Investigating</span>
                </div>
                <div className="preview-grid">
                  <div className="trace-card">
                    <div className="card-label">Error trace</div>
                    <pre><b>Traceback</b>{`\n  File "billing/service.py", line 18\nModuleNotFoundError:\n  No module named 'payments'`}</pre>
                  </div>
                  <div className="cause-card">
                    <div className="card-label">Top hypotheses</div>
                    <div className="hypothesis">
                      <span>1</span><div><strong>Missing dependency</strong><small>Pattern: import resolution</small></div><b>82%</b>
                    </div>
                    <div className="hypothesis muted">
                      <span>2</span><div><strong>Virtualenv mismatch</strong><small>Pattern: environment drift</small></div><b>68%</b>
                    </div>
                  </div>
                </div>
                <div className="preview-footer">
                  <span><i className="green-dot" /> Confidence explanation available</span>
                  <button>View investigation <ArrowRight size={13} /></button>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="workflow" id="workflow">
          <div className="section-heading">
            <span>Complete debugging workflow</span>
            <h2>From first traceback to verified knowledge.</h2>
          </div>
          <div className="workflow-list">
            {[
              ['01', 'Capture', 'Import an error, trace and environment context.'],
              ['02', 'Analyze', 'Classify patterns and rank probable root causes.'],
              ['03', 'Investigate', 'Compare evidence and capture your next steps.'],
              ['04', 'Remember', 'Save confirmed resolutions to searchable knowledge.'],
            ].map(([number, title, copy]) => (
              <article key={number}><b>{number}</b><h3>{title}</h3><p>{copy}</p></article>
            ))}
          </div>
        </section>

        <section className="features" id="features">
          <article className="feature-card large">
            <div className="feature-icon"><Search /></div>
            <h3>Error intelligence</h3>
            <p>Rule-based classification with explicit evidence, not a black-box verdict.</p>
            <div className="code-sample"><span>classify(error)</span><pre>{`{
  category: "Dependency errors",
  evidence: ["modulenotfounderror"]
}`}</pre></div>
          </article>
          <article className="feature-card">
            <div className="feature-icon cyan"><Network /></div>
            <h3>Root-cause ranking</h3>
            <p>Compare ranked hypotheses and keep confidence clearly labeled as heuristic scoring.</p>
          </article>
          <article className="feature-card">
            <div className="feature-icon violet"><Database /></div>
            <h3>Engineering memory</h3>
            <p>Turn resolved investigations into verified, team-ready knowledge.</p>
          </article>
        </section>

        <section className="security" id="security">
          <div className="security-icon"><ShieldCheck /></div>
          <div><span>Security by design</span><h2>Your debugging data stays yours.</h2></div>
          <p>Logs are redacted before storage. Access is protected by JWT authorization and every debug session is owned by an account.</p>
        </section>
      </main>

      <footer>
        <div className="brand"><span className="brand-mark"><Braces size={19} /></span>DevReplay <b>AI</b></div>
        <span>Understand. Reproduce. Resolve. Remember.</span>
        <small>© 2026 DevReplay AI</small>
      </footer>
    </div>
  )
}
