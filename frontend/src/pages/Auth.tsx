import { useState } from 'react'
import { ArrowLeft, Braces, LoaderCircle } from 'lucide-react'
import { api, setSession } from '../lib/api'

interface Props {
  onBack: () => void
  onAuthenticated: () => void
}

export function Auth({ onBack, onAuthenticated }: Props) {
  const [mode, setMode] = useState<'login' | 'register' | 'reset' | 'confirm'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (mode === 'reset') {
        const result = await api<{ message: string; reset_token?: string }>('/auth/password-reset/request', {
          method: 'POST',
          body: JSON.stringify({ email }),
        })
        setResetToken(result.reset_token || '')
        setError(result.message)
        setMode('confirm')
        return
      }

      if (mode === 'confirm') {
        await api('/auth/password-reset/confirm', {
          method: 'POST',
          body: JSON.stringify({ token: resetToken, new_password: password }),
        })
        setError('Password reset. Sign in with your new password.')
        setMode('login')
        setPassword('')
        return
      }

      const response = await api<{ access_token: string; refresh_token: string }>(`/auth/${mode}`, {
        method: 'POST',
        body: JSON.stringify(mode === 'register' ? { name, email, password } : { email, password }),
      })
      setSession(response.access_token, response.refresh_token)
      onAuthenticated()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <button className="auth-back" onClick={onBack}><ArrowLeft size={16} /> Back to home</button>
      <div className="auth-card">
        <div className="auth-brand"><span className="brand-mark"><Braces size={20} /></span><strong>DevReplay AI</strong></div>
        <h1>{mode === 'login' ? 'Welcome back' : mode === 'register' ? 'Create your workspace' : mode === 'confirm' ? 'Choose a new password' : 'Reset your password'}</h1>
        <p>{mode === 'login' ? 'Continue your debugging investigations.' : mode === 'register' ? 'Start capturing and resolving engineering issues.' : mode === 'confirm' ? 'Paste the reset token from your email or development response.' : 'Enter the email associated with your account.'}</p>
        <form onSubmit={submit}>
          {mode === 'register' && (
            <label>Full name<input value={name} onChange={event => setName(event.target.value)} required minLength={2} placeholder="Alex Morgan" /></label>
          )}
          {mode !== 'confirm' && <label>Work email<input type="email" value={email} onChange={event => setEmail(event.target.value)} required placeholder="you@company.com" /></label>}
          {mode === 'confirm' && <label>Reset token<input value={resetToken} onChange={event => setResetToken(event.target.value)} required placeholder="Paste reset token" /></label>}
          {(mode === 'login' || mode === 'register' || mode === 'confirm') && <label>{mode === 'confirm' ? 'New password' : 'Password'}<input type="password" value={password} onChange={event => setPassword(event.target.value)} required minLength={8} placeholder="At least 8 characters" /></label>}
          {error && <div className="form-error">{error}</div>}
          <button className="button primary auth-submit" disabled={loading}>
            {loading ? <LoaderCircle className="spin" size={17} /> : null}
            {mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'confirm' ? 'Save new password' : 'Request reset'}
          </button>
        </form>
        <button className="mode-switch" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
          {mode === 'login' ? 'New to DevReplay? Create an account' : 'Already have an account? Sign in'}
        </button>
        {mode === 'login' && <button className="mode-switch" onClick={() => { setError(''); setMode('reset') }}>Forgot your password?</button>}
      </div>
    </div>
  )
}
