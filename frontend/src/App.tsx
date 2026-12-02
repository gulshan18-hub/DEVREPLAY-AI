import { useState } from 'react'
import { Auth } from './pages/Auth'
import { Dashboard } from './pages/Dashboard'
import { Landing } from './pages/Landing'
import { getToken } from './lib/api'
import './App.css'

type View = 'landing' | 'auth' | 'dashboard'

export default function App() {
  const [view, setView] = useState<View>(() => {
    if (window.location.hash === '#demo') return 'auth'
    return getToken() ? 'dashboard' : 'landing'
  })

  if (view === 'dashboard') return <Dashboard onLogout={() => setView('landing')} />
  if (view === 'auth') return <Auth onBack={() => setView('landing')} onAuthenticated={() => setView('dashboard')} />
  return <Landing onStart={() => setView('auth')} onDemo={() => document.querySelector('#demo')?.scrollIntoView({ behavior: 'smooth' })} />
}
