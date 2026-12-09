import { useEffect, useState } from 'react'

import {
  BrowserRouter,
  NavLink,
  Route,
  Routes,
  Link,
  useLocation,
} from 'react-router-dom'

import {
  ShieldCheck,
  LayoutDashboard,
  Search,
  Bot,
  BookOpen,
  FileText,
  Network,
  LibraryBig,
  BadgeCheck,
  ChartNoAxesCombined,
  PanelLeftClose,
  PanelLeftOpen,
  Sun,
  Moon,
  Database,
  Activity,
  ArrowUpRight,
  ArrowRight,
  Sparkles,
  Globe2,
  Clock3,
  RefreshCw,
  Menu,
  X,
  Layers3,
  CircleCheck,
  TriangleAlert,
} from 'lucide-react'

import { motion, useReducedMotion } from 'motion/react'
import { Toaster, toast } from 'sonner'
import PaperDiscovery from './pages/PaperDiscovery'
import { systemAPI } from './services/api'
import AgenticResearch from './pages/AgenticResearch'
import DocumentWorkspace from './pages/DocumentWorkspace'
import LiteratureReview from './pages/LiteratureReview'
import CitationVerifier from './pages/CitationVerifier'
import ResearchLibrary from './pages/ResearchLibrary'
import CitationNetwork from './pages/CitationNetwork'
import AnalyticsDashboard from './pages/AnalyticsDashboard'
const navigation = [
  {
    name: 'Dashboard',
    path: '/',
    icon: LayoutDashboard,
  },
  {
    name: 'Paper Discovery',
    path: '/research',
    icon: Search,
  },
  {
    name: 'Agentic Research',
    path: '/agentic',
    icon: Bot,
  },
  {
    name: 'Literature Review',
    path: '/slr',
    icon: BookOpen,
  },
  {
    name: 'PDF Assistant',
    path: '/documents',
    icon: FileText,
  },
  {
    name: 'Document Auditor',
    path: '/audit',
    icon: ShieldCheck,
  },
  {
    name: 'Citation Verifier',
    path: '/citations',
    icon: BadgeCheck,
  },
  {
    name: 'Citation Network',
    path: '/network',
    icon: Network,
  },
  {
    name: 'Research Library',
    path: '/library',
    icon: LibraryBig,
  },
  {
    name: 'Analytics',
    path: '/analytics',
    icon: ChartNoAxesCombined,
  },
]

interface AcademicSource {
  name: string
  configuration_status: string
}

interface APIStats {
  total_requests: number
  success_rate: number
  average_response_time: number
}

function Dashboard() {
  const reduceMotion = useReducedMotion()
  const [sources, setSources] = useState<AcademicSource[]>([])
  const [stats, setStats] = useState<APIStats | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(false)

  async function loadDashboard() {
    setLoading(true)
    setError(false)

    try {
      const [sourceResponse, performanceResponse] =
        await Promise.all([
          systemAPI.sources(),
          systemAPI.performance(),
        ])

      setSources(sourceResponse.data.sources)
      setStats(performanceResponse.data.api)
    } catch {
      setError(true)
      toast.error('Unable to connect to the research backend.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadDashboard()
  }, [])

  const configured = sources.filter(
    (source) => source.configuration_status === 'configured'
  ).length

  const metrics = [
    {
      label: 'Academic sources',
      value: sources.length || '—',
      icon: Database,
      detail: `${configured} configured`,
      color: 'cyan',
    },
    {
      label: 'API requests',
      value: stats?.total_requests ?? '—',
      icon: Activity,
      detail: 'Current server session',
      color: 'green',
    },
    {
      label: 'Request success rate',
      value: stats && stats.total_requests > 0 ? `${stats.success_rate}%` : '—',
      icon: ShieldCheck,
      detail: 'HTTP request outcomes',
      color: 'purple',
    },
    {
      label: 'Average response',
      value: stats
        ? `${stats.average_response_time.toFixed(2)}s`
        : '—',
      icon: Clock3,
      detail: 'API processing time',
      color: 'amber',
    },
  ]

  const quickActions = [
    {
      title: 'Discover research',
      description:
        'Find relevant studies across academic databases.',
      icon: Search,
      path: '/research',
    },
    {
      title: 'Agentic research',
      description:
        'Run intelligent research with human oversight.',
      icon: Bot,
      path: '/agentic',
    },
    {
      title: 'Verify a citation',
      description:
        'Validate publication metadata and DOI records.',
      icon: BadgeCheck,
      path: '/citations',
    },
    {
      title: 'Audit a document',
      description:
        'Evaluate claims against actual research evidence.',
      icon: FileText,
      path: '/audit',
    },
  ]

  return (
    <motion.div
      initial={reduceMotion ? false : { opacity: 0, y: 5 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: reduceMotion ? 0 : 0.25 }}
      className="dashboard"
    >
      <section className="hero-panel">
        <div className="hero-content">
          <div className="eyebrow">
            <Sparkles size={15} />
            INTELLIGENT RESEARCH WORKSPACE
          </div>

          <h1>
            Research with
            <br />
            <span>confidence.</span>
          </h1>

          <p>
            Discover scholarly literature, validate evidence,
            and generate trustworthy research with intelligent
            AI agents.
          </p>

          <div className="hero-actions">
            <Link to="/research" className="primary-button">
              <Search size={18} />
              Discover papers
              <ArrowRight size={17} />
            </Link>

            <Link to="/agentic" className="secondary-button">
              <Bot size={18} />
              Agentic research
            </Link>
          </div>
        </div>

        <div className="hero-art" aria-hidden="true">
          <div className="orbit orbit-outer" />
          <div className="orbit orbit-middle" />
          <div className="orbit orbit-inner" />

          <div className="orbit-center">
            <ShieldCheck size={65} strokeWidth={1.3} />
          </div>

          <div className="satellite satellite-one">
            <Database size={23} />
          </div>

          <div className="satellite satellite-two">
            <Network size={23} />
          </div>

          <div className="satellite satellite-three">
            <Bot size={23} />
          </div>

          <div className="satellite satellite-four">
            <BadgeCheck size={23} />
          </div>
        </div>
      </section>

      <div className="section-heading">
        <div>
          <h2>Workspace overview</h2>
          <p>Research infrastructure and live API statistics.</p>
        </div>

        <button
          className="icon-button"
          onClick={() => void loadDashboard()}
          disabled={loading}
          aria-label="Refresh dashboard"
          title="Refresh dashboard"
        >
          <RefreshCw
            size={18}
            className={loading ? 'spinning' : ''}
          />
        </button>
      </div>

      {error && (
        <div className="warning-message">
          <TriangleAlert size={18} />
          Backend unavailable. Start FastAPI and refresh.
        </div>
      )}

      <section className="metrics-grid">
        {metrics.map((metric, index) => (
          <motion.article
            key={metric.label}
            className="metric-card"
            initial={reduceMotion ? false : { opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: reduceMotion ? 0 : 0.22, delay: reduceMotion ? 0 : Math.min(index * 0.035, 0.12) }}
          >
            <div className={`metric-icon ${metric.color}`}>
              <metric.icon size={21} />
            </div>

            <p>{metric.label}</p>
            <h3>{loading ? '...' : metric.value}</h3>

            <span>{metric.detail}</span>
          </motion.article>
        ))}
      </section>

      <div className="section-heading">
        <div>
          <h2>Research tools</h2>
          <p>Everything you need for evidence-based research.</p>
        </div>
      </div>

      <section className="tools-grid">
        {quickActions.map((action) => (
          <Link
            to={action.path}
            className="tool-card"
            key={action.title}
          >
            <div className="tool-icon">
              <action.icon size={25} />
            </div>

            <div>
              <h3>{action.title}</h3>
              <p>{action.description}</p>
            </div>

            <ArrowUpRight
              size={19}
              className="tool-arrow"
            />
          </Link>
        ))}
      </section>

      <div className="section-heading">
        <div>
          <h2>Academic data sources</h2>
          <p>Connected research database configurations.</p>
        </div>

        <span className="neutral-badge">
          {sources.length} sources
        </span>
      </div>

      <section className="source-panel">
        {sources.length === 0 && (
          <p className="muted">
            {loading
              ? 'Loading sources...'
              : 'No source information available.'}
          </p>
        )}

        {sources.map((source) => {
          const ready =
            source.configuration_status === 'configured'

          return (
            <div
              key={source.name}
              className="source-row"
            >
              <div className="source-icon">
                <Database size={18} />
              </div>

              <span className="source-name">
                {source.name}
              </span>

              <span
                className={
                  ready
                    ? 'status-badge success'
                    : 'status-badge warning'
                }
              >
                <span className="status-dot" />

                {ready
                  ? 'Configured'
                  : source.configuration_status
                      .replaceAll('_', ' ')}
              </span>
            </div>
          )
        })}
      </section>
    </motion.div>
  )
}

// Temporary page until its functional module is implemented
function ModulePreview({
  title,
  description,
}: {
  title: string
  description: string
}) {
  return (
    <motion.section
      className="module-preview"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
    >
      <div className="preview-icon">
        <Layers3 size={42} />
      </div>

      <span className="neutral-badge">Navigation</span>

      <h1>{title}</h1>
      <p>{description}</p>

      <Link to="/" className="secondary-button">
        <ArrowRight size={17} />
        Return to dashboard
      </Link>
    </motion.section>
  )
}

function Workspace() {
  const location = useLocation()

  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)

  const [theme, setTheme] = useState<'dark' | 'light'>(
    () => localStorage.getItem('vra-theme') === 'light'
      ? 'light'
      : 'dark'
  )

  const [backendOnline, setBackendOnline] = useState<
    boolean | null
  >(null)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('vra-theme', theme)
  }, [theme])

  // Close the mobile drawer when navigating, resizing to desktop, or pressing Escape.
  useEffect(() => {
    setMobileOpen(false)
  }, [location.pathname])

  useEffect(() => {
    if (!mobileOpen) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileOpen(false)
    }
    const onResize = () => {
      if (window.innerWidth > 800) setMobileOpen(false)
    }
    window.addEventListener('keydown', onKey)
    window.addEventListener('resize', onResize)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('resize', onResize)
    }
  }, [mobileOpen])

  // Lightweight health monitoring
  useEffect(() => {
    let active = true
    let pending = false

    async function checkHealth() {
      if (pending) return
      pending = true
      try {
        await systemAPI.health()
        if (active) setBackendOnline(true)
      } catch {
        if (active) setBackendOnline(false)
      } finally {
        pending = false
      }
    }

    void checkHealth()

    const interval = window.setInterval(
      checkHealth,
      30000
    )

    return () => {
      active = false
      window.clearInterval(interval)
    }
  }, [])

  const currentPage =
    navigation.find((item) => item.path === location.pathname)
      ?.name || 'Workspace'

  return (
    <div
      className={`app-shell ${collapsed ? 'collapsed' : ''}`}
    >
      {mobileOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={`sidebar ${mobileOpen ? 'mobile-open' : ''}`}
      >
        <div className="brand">
          <div className="brand-mark">
            <ShieldCheck size={25} />
          </div>

          {(!collapsed || mobileOpen) && (
            <div className="brand-text">
              <strong>VERIFIED</strong>
              <span>RESEARCH ASSISTANT</span>
            </div>
          )}

          <button
            className="mobile-close icon-button"
            onClick={() => setMobileOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>
        </div>

        <div className="navigation-label">
          WORKSPACE
        </div>

        <nav className="navigation">
          {navigation.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              title={item.name}
              aria-label={item.name}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `nav-item ${isActive ? 'active' : ''}`
              }
            >
              <item.icon size={19} />

              {(!collapsed || mobileOpen) && <span>{item.name}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          {(!collapsed || mobileOpen) && (
            <div className="sidebar-info">
              <Globe2 size={18} />
              <div>
                <strong>Research workspace</strong>
                <small>Evidence-first architecture</small>
              </div>
            </div>
          )}

          <button
            className="collapse-button"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!collapsed}
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed
              ? <PanelLeftOpen size={20} />
              : <PanelLeftClose size={20} />
            }

            {!collapsed && <span>Collapse sidebar</span>}
          </button>
        </div>
      </aside>

      <main className="main-workspace">
        <header className="topbar">
          <div className="topbar-title">
            <button
              className="mobile-menu icon-button"
              aria-label="Open navigation"
              aria-expanded={mobileOpen}
              onClick={() => setMobileOpen(true)}
            >
              <Menu size={22} />
            </button>

            <span className="breadcrumb">Workspace</span>
            <span className="breadcrumb-divider">/</span>
            <strong>{currentPage}</strong>
          </div>

          <div className="topbar-actions">
            <span
              className={`status-badge ${
                backendOnline === true
                  ? 'success'
                  : 'warning'
              }`}
            >
              {backendOnline === true
                ? <CircleCheck size={14} />
                : <span className="status-dot" />
              }

              {backendOnline === null
                ? 'Connecting'
                : backendOnline
                  ? 'API online'
                  : 'API offline'
              }
            </span>

            <button
              className="icon-button"
              aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
              title={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
              onClick={() =>
                setTheme(theme === 'dark' ? 'light' : 'dark')
              }
            >
              {theme === 'dark'
                ? <Sun size={19} />
                : <Moon size={19} />
              }
            </button>
          </div>
        </header>

        <div className="page-content">
          <Routes>
            <Route
  path="/documents"
  element={
    <DocumentWorkspace key="assistant" mode="assistant" />
  }
/>
<Route path="/analytics" element={<AnalyticsDashboard />} />
<Route path="/network" element={<CitationNetwork />} />
<Route path="/library" element={<ResearchLibrary />} />
<Route path="/citations" element={<CitationVerifier />} />
<Route path="/slr" element={<LiteratureReview />} />
<Route
  path="/audit"
  element={
    <DocumentWorkspace key="audit" mode="audit" />
  }
/>
            <Route path="/" element={<Dashboard />} />
<Route path="/agentic" element={<AgenticResearch />} />
<Route path="/research" element={<PaperDiscovery />} />
            <Route
              path="*"
              element={
                <ModulePreview
                  title="Page not found"
                  description="Return to your research dashboard."
                />
              }
            />
          </Routes>
        </div>

        <footer className="footer">
          <span>Verified Research Assistant</span>
          <span>Research with integrity.</span>
        </footer>
      </main>

      <Toaster
        theme={theme}
        position="bottom-right"
        richColors
      />
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Workspace />
    </BrowserRouter>
  )
}
