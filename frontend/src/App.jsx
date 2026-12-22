import { lazy, Suspense, useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Activity, ArrowRight, AudioLines, Boxes, ChevronDown, ChevronLeft, ChevronRight, Database, FlaskConical, LayoutGrid, LogOut, Menu, Moon, Package, ReceiptText, Settings as SettingsIcon, Sparkles, Sun, Tags, TrendingUp } from 'lucide-react'
import { NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { ErrorState, Field, Loading, notify, Submit } from './components/common/UI'
import { login, logout, profile } from './services/authService'
import { useSession } from './stores/session'

const Dashboard = lazy(() => import('./pages/Dashboard'))
const Analytics = lazy(() => import('./pages/Analytics'))
const Assistant = lazy(() => import('./pages/Assistant'))
const Settings = lazy(() => import('./pages/Settings'))
const loadRetail = () => import('./pages/Retail')
const Products = lazy(() => loadRetail().then((pages) => ({ default: pages.Products })))
const Sales = lazy(() => loadRetail().then((pages) => ({ default: pages.Sales })))
const Inventory = lazy(() => loadRetail().then((pages) => ({ default: pages.Inventory })))
const loadML = () => import('./pages/ML')
const Classification = lazy(() => loadML().then((pages) => ({ default: pages.Classification })))
const Datasets = lazy(() => loadML().then((pages) => ({ default: pages.Datasets })))
const Forecast = lazy(() => loadML().then((pages) => ({ default: pages.Forecast })))
const MachineLearning = lazy(() => loadML().then((pages) => ({ default: pages.MachineLearning })))

const nav = [
  ['Overview', [['/', 'Dashboard', LayoutGrid], ['/assistant', 'AI assistant', Sparkles]]],
  ['Operations', [['/sales', 'Sales', ReceiptText], ['/products', 'Products', Package],
    ['/inventory', 'Inventory', Boxes], ['/analytics', 'Analytics', Activity]]],
  ['Intelligence', [['/ml', 'ML center', FlaskConical], ['/forecast', 'Sales prediction', TrendingUp],
    ['/classification', 'Product classification', Tags], ['/datasets', 'Datasets', Database]]],
  ['Workspace', [['/settings', 'Settings', SettingsIcon]]],
]
const titles = Object.fromEntries(nav.flatMap(([, items]) => items.map(([path, title]) => [path, title])))

function Brand() {
  return <span className="brand"><span className="brand-icon"><AudioLines size={21} strokeWidth={2.4} /></span>
    <span className="brand-name">Sam’s AI<small>RETAIL INTELLIGENCE</small></span></span>
}

function Login() {
  const { setToken } = useSession()
  const cache = useQueryClient()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  async function authenticate(event) {
    event.preventDefault()
    const credentials = Object.fromEntries(new FormData(event.currentTarget))
    setBusy(true); setError(null)
    try {
      const { access_token } = await login(credentials)
      cache.clear()
      setToken(access_token)
    } catch (error) {
      setError(error)
    } finally {
      setBusy(false)
    }
  }
  return <main className="login-layout">
    <div className="login-story"><Brand />
      <div><span className="login-kicker"><span /> RETAIL INTELLIGENCE</span>
        <h1>A clearer view<br />of your store.</h1>
        <p>Track daily operations, understand sales trends and forecast what comes next.</p></div>
      <div className="login-bottom"><span>Retail store + café</span><span>Asia / Ho Chi Minh City</span></div>
    </div>
    <div className="login-main"><form className="login-form" onSubmit={authenticate}>
      <div className="mobile-brand"><Brand /></div>
      <h2>Sign in to your workspace</h2><p>Use your local administrator or manager account.</p>
      <Field title="Username"><input name="username" autoComplete="username" required maxLength={160} placeholder="Enter your username" /></Field>
      <Field title="Password"><input name="password" autoComplete="current-password" type="password" required placeholder="Enter your password" /></Field>
      {error && <ErrorState error={error} />}
      <Submit busy={busy}>Sign in <ArrowRight size={16} /></Submit>
    </form></div>
  </main>
}

function Workspace({ user }) {
  const { theme, toggleTheme, setToken } = useSession()
  const cache = useQueryClient()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [collapsed, setCollapsed] = useState(false)
  const [mobile, setMobile] = useState(false)
  const [profileMenu, setProfileMenu] = useState(false)
  async function signOut() {
    const result = await notify(logout)
    if (result) { cache.clear(); setToken(null); navigate('/') }
  }
  return <div className={'workspace ' + (collapsed ? 'collapsed' : '')}>
    {mobile && <button aria-label="Close menu" className="scrim" onClick={() => setMobile(false)} />}
    <aside className={'sidebar ' + (mobile ? 'visible' : '')}>
      <div className="sidebar-head"><NavLink to="/" onClick={() => setMobile(false)} aria-label="Sam’s AI dashboard"><Brand /></NavLink>
        <button className="icon-button collapse-button" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          onClick={() => setCollapsed(!collapsed)}>{collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}</button></div>
      <nav aria-label="Main navigation">{nav.map(([group, items]) => <div className="nav-group" key={group}><div className="nav-label">{group}</div>
        {items.map(([path, title, Icon]) => <NavLink key={path} end to={path} title={title} onClick={() => setMobile(false)}>
          <Icon size={17} /><span>{title}</span>{path === '/assistant' && <span className="nav-dot" />}</NavLink>)}</div>)}</nav>
      <div className="sidebar-footer"><span className="connection-dot" /><span>Local workspace</span></div>
    </aside>
    <div className="work-main"><header className="topbar">
      <div className="breadcrumbs"><button className="icon-button mobile-menu" aria-label="Open menu" onClick={() => setMobile(true)}><Menu size={20} /></button>
        <span>Workspace</span><ChevronRight size={13} /><strong>{titles[pathname] || 'Page'}</strong></div>
      <div className="actions"><button className="icon-button theme-button" onClick={toggleTheme} aria-label="Toggle theme">
        {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}</button><div className="profile-menu">
        <button className="profile-button" aria-expanded={profileMenu} aria-label="Account menu" onClick={() => setProfileMenu(!profileMenu)}>
          <span className="avatar">{user.username.slice(0, 2).toUpperCase()}</span><span className="profile-label">{user.username}<small>{user.role}</small></span><ChevronDown size={14} /></button>
        {profileMenu && <div className="profile-popover"><button onClick={() => { navigate('/settings'); setProfileMenu(false) }}><SettingsIcon size={16} /> Profile settings</button>
          <button onClick={signOut}><LogOut size={16} /> Sign out</button></div>}
      </div></div>
    </header><main className="content"><Suspense fallback={<Loading />}><Routes>
      <Route path="/" element={<Dashboard />} /><Route path="/assistant" element={<Assistant />} />
      <Route path="/sales" element={<Sales />} /><Route path="/products" element={<Products user={user} />} />
      <Route path="/inventory" element={<Inventory />} /><Route path="/analytics" element={<Analytics />} />
      <Route path="/ml" element={<MachineLearning user={user} />} /><Route path="/forecast" element={<Forecast />} />
      <Route path="/classification" element={<Classification />} /><Route path="/datasets" element={<Datasets user={user} />} />
      <Route path="/settings" element={<Settings user={user} />} /><Route path="*" element={<h1>Page not found</h1>} />
    </Routes></Suspense></main></div>
  </div>
}

export default function App() {
  const { token, theme } = useSession()
  const user = useQuery({ queryKey: ['profile', token], queryFn: profile, enabled: Boolean(token), retry: false })
  useEffect(() => { document.documentElement.dataset.theme = theme }, [theme])
  if (!token) return <Login />
  if (user.isPending) return <main className="content"><Loading /></main>
  if (user.isError) return <main className="content"><ErrorState error={user.error} retry={user.refetch} /></main>
  return <Workspace user={user.data} />
}
