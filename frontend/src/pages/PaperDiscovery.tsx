import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import {
  Search,
  Database,
  Filter,
  CalendarDays,
  BookOpen,
  ExternalLink,
  GraduationCap,
  Bookmark,
  ShieldCheck,
  FileDown,
  Quote,
  ChevronDown,
  ChevronUp,
  LoaderCircle,
  TriangleAlert,
  RotateCcw,
} from 'lucide-react'

import { motion } from 'motion/react'
import { toast } from 'sonner'

import api, {
  systemAPI,
  researchAPI,
  citationAPI,
} from '../services/api'


interface ResearchPaper {
  paper_id: string
  title: string
  authors: string[]
  year: number | null
  abstract: string
  doi: string | null
  url: string | null
  pdf_url: string | null
  source: string
  publisher: string | null
  journal: string | null
  citation_count: number | null
  citation_count_source?: string | null
  is_open_access: boolean | null
  retrieval_sources: string[]
  relevance_score: number | null
}


interface AcademicSource {
  name: string
  configuration_status: string
}


interface SearchResult {
  status: string
  total_retrieved: number
  total_unique: number
  total_returned: number
  execution_time: number
  papers: ResearchPaper[]
  errors: string[]
}


// Allow only normal web links
function safeUrl(url: string | null) {
  if (!url) return null

  try {
    const parsed = new URL(url)

    return ['http:', 'https:'].includes(parsed.protocol)
      ? parsed.href
      : null

  } catch {
    return null
  }
}


function PaperCard({
  paper,
  index,
}: {
  paper: ResearchPaper
  index: number
}) {

  const [expanded, setExpanded] = useState(false)
  const [saved, setSaved] = useState(false)

  const [busy, setBusy] = useState<
    'citation' | 'integrity' | 'save' | null
  >(null)

  const [citationStatus, setCitationStatus] =
    useState<string | null>(null)

  const [integrityStatus, setIntegrityStatus] =
    useState<string | null>(null)

  const scholarUrl =
    'https://scholar.google.com/scholar?q=' +
    encodeURIComponent(paper.title)

  const originalUrl = safeUrl(
    paper.doi
      ? `https://doi.org/${paper.doi}`
      : paper.url
  )

  const pdfUrl = safeUrl(paper.pdf_url)


  async function verifyCitation() {

    if (!paper.doi) return

    setBusy('citation')

    try {
      const response = await citationAPI.verify(paper.doi)

      setCitationStatus(response.data.status)

      if (response.data.status === 'verified') {
        toast.success('Citation metadata verified.')
      } else {
        toast.warning('Citation requires further review.')
      }

    } catch {
      toast.error('Citation verification failed.')
    } finally {
      setBusy(null)
    }
  }


  async function checkIntegrity() {

    if (!paper.doi) return

    setBusy('integrity')

    try {
      const response = await citationAPI.integrity(paper.doi)

      setIntegrityStatus(response.data.status)

      if (response.data.status === 'no_issues_found') {
        toast.success('No known publication issues detected.')
      } else {
        toast.warning('Publication requires attention.')
      }

    } catch {
      toast.error('Integrity check failed.')
    } finally {
      setBusy(null)
    }
  }


  async function savePaper() {

    setBusy('save')

    try {
      await api.post('/library/references', {
        paper,
      })

      setSaved(true)

      toast.success('Paper saved to research library.')

    } catch {
      toast.error('Unable to save paper.')
    } finally {
      setBusy(null)
    }
  }


  return (
    <motion.article
      className="paper-card"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2, delay: Math.min(index * 0.04, 0.3) }}
    >
      <div className="paper-top">

        <div className="paper-number">
          {String(index + 1).padStart(2, '0')}
        </div>

        <div className="paper-badges">

          <span className="neutral-badge">
            <Database size={13} />
            {paper.source}
          </span>

          <span
            className="neutral-badge"
            title="Database-reported citation count. Counts may differ across databases and are not a measure of authenticity."
          >
            <Quote size={13} />
            {typeof paper.citation_count === 'number' &&
              Number.isFinite(paper.citation_count) &&
              paper.citation_count >= 0
              ? `Cited by ${paper.citation_count.toLocaleString()} · ${paper.citation_count_source?.trim() || "Source not recorded"}`
              : 'Citations: Not available'}
          </span>

          {paper.is_open_access === true && (
            <span className="status-badge success">
              Open access
            </span>
          )}

          {citationStatus && (
            <span
              className={`status-badge ${
                citationStatus === 'verified'
                  ? 'success'
                  : 'warning'
              }`}
            >
              Citation: {citationStatus.replaceAll('_', ' ')}
            </span>
          )}

          {integrityStatus && (
            <span
              className={`status-badge ${
                integrityStatus === 'no_issues_found'
                  ? 'success'
                  : integrityStatus === 'retracted'
                    ? 'danger'
                    : 'warning'
              }`}
            >
              Integrity: {integrityStatus.replaceAll('_', ' ')}
            </span>
          )}

        </div>

      </div>

      <h2 className="paper-title">
        {paper.title}
      </h2>

      <p className="paper-authors">

        {paper.authors?.length
          ? paper.authors.slice(0, 6).join(', ')
          : 'Author information unavailable'}

        {paper.authors?.length > 6 && ' et al.'}

      </p>

      <div className="paper-metadata">

        {paper.year && (
          <span>
            <CalendarDays size={15} />
            {paper.year}
          </span>
        )}

        {paper.journal && (
          <span>
            <BookOpen size={15} />
            {paper.journal}
          </span>
        )}

      </div>

      {paper.publisher && (
        <p className="paper-publisher">
          Publisher: {paper.publisher}
        </p>
      )}

      {paper.doi && (
        <p className="paper-doi">
          DOI: {paper.doi}
        </p>
      )}

      {paper.abstract && (
        <div className="abstract-section">

          <strong>Abstract</strong>

          <p className={!expanded ? 'abstract-clamped' : ''}>
            {paper.abstract}
          </p>

          <button
            type="button"
            className="text-button"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? 'Show less' : 'Read full abstract'}

            {expanded
              ? <ChevronUp size={15} />
              : <ChevronDown size={15} />
            }
          </button>

        </div>
      )}

      {paper.retrieval_sources?.length > 1 && (
        <div className="matched-sources">
          Also retrieved from: {paper.retrieval_sources.join(', ')}
        </div>
      )}

      <div className="paper-actions">

        {originalUrl && (
          <a
            href={originalUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="small-action"
          >
            <ExternalLink size={15} />
            Original paper
          </a>
        )}

        <a
          href={scholarUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="small-action"
        >
          <GraduationCap size={16} />
          Google Scholar
        </a>

        {pdfUrl && (
          <a
            href={pdfUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="small-action"
          >
            <FileDown size={15} />
            View PDF
          </a>
        )}

        <button
          className="small-action"
          disabled={!paper.doi || busy !== null}
          onClick={() => void verifyCitation()}
          title={paper.doi ? 'Verify citation' : 'DOI unavailable'}
        >
          {busy === 'citation'
            ? <LoaderCircle size={15} className="spinning" />
            : <ShieldCheck size={15} />
          }

          Verify citation
        </button>

        <button
          className="small-action"
          disabled={!paper.doi || busy !== null}
          onClick={() => void checkIntegrity()}
        >
          {busy === 'integrity'
            ? <LoaderCircle size={15} className="spinning" />
            : <ShieldCheck size={15} />
          }

          Check integrity
        </button>

        <button
          className={`small-action ${saved ? 'saved-action' : ''}`}
          disabled={saved || busy !== null}
          onClick={() => void savePaper()}
        >
          {busy === 'save'
            ? <LoaderCircle size={15} className="spinning" />
            : <Bookmark size={15} />
          }

          {saved ? 'Saved' : 'Save paper'}
        </button>

      </div>

    </motion.article>
  )
}


export default function PaperDiscovery() {

  const [query, setQuery] = useState('')
  const [limit, setLimit] = useState(15)
  const [yearFrom, setYearFrom] = useState('')
  const [yearTo, setYearTo] = useState('')
  const [publisher, setPublisher] = useState('')
  const [sortBy, setSortBy] = useState('relevance')
  const [openAccess, setOpenAccess] = useState(false)

  const [sources, setSources] = useState<AcademicSource[]>([])
  const [selectedSources, setSelectedSources] = useState<string[]>([])
  const [publishers, setPublishers] = useState<string[]>([])

  const [showFilters, setShowFilters] = useState(true)
  const [loading, setLoading] = useState(false)

  const [result, setResult] =
    useState<SearchResult | null>(null)

  const [error, setError] = useState('')


  useEffect(() => {

    async function loadOptions() {

      try {
        const [sourceResponse, publisherResponse] =
          await Promise.all([
            systemAPI.sources(),
            systemAPI.publishers(),
          ])

        const availableSources: AcademicSource[] =
          sourceResponse.data.sources

        setSources(availableSources)

        // Select configured sources by default
        setSelectedSources(
          availableSources
            .filter(source =>
              source.configuration_status === 'configured'
            )
            .map(source => source.name)
        )

        setPublishers(publisherResponse.data.publishers)

      } catch {
        toast.error('Unable to load search options.')
      }
    }

    void loadOptions()

  }, [])


  function toggleSource(sourceName: string) {

    setSelectedSources(previous =>
      previous.includes(sourceName)

        ? previous.filter(name => name !== sourceName)

        : [...previous, sourceName]
    )
  }


  function resetFilters() {

    setLimit(15)
    setYearFrom('')
    setYearTo('')
    setPublisher('')
    setSortBy('relevance')
    setOpenAccess(false)

    setSelectedSources(
      sources
        .filter(source =>
          source.configuration_status === 'configured'
        )
        .map(source => source.name)
    )
  }


  async function searchPapers(event: FormEvent) {

    event.preventDefault()

    if (!query.trim()) {
      toast.warning('Enter a research topic.')
      return
    }

    if (!publisher && selectedSources.length === 0) {
      toast.warning('Select at least one academic source.')
      return
    }

    if (
      yearFrom &&
      yearTo &&
      Number(yearFrom) > Number(yearTo)
    ) {
      toast.warning('Invalid publication year range.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {

      const response = await researchAPI.search({

        query: query.trim(),

        limit,

        sources: publisher
          ? ['OpenAlex']
          : selectedSources,

        year_from: yearFrom ? Number(yearFrom) : null,

        year_to: yearTo ? Number(yearTo) : null,

        publisher: publisher || null,

        sort_by: sortBy,

        open_access_only: openAccess,

        parallel: true,

      })

      setResult(response.data)

      if (response.data.status === 'failed') {
        toast.error('All selected sources failed.')
      } else if (response.data.status === 'partial_success') {
        toast.warning('Search completed with source warnings.')
      } else {
        toast.success(
          `${response.data.total_returned} papers retrieved.`
        )
      }

    } catch {

      setError(
        'Research search failed. Check the backend connection and filters.'
      )

      toast.error('Research search failed.')

    } finally {
      setLoading(false)
    }
  }


  return (
    <div className="discovery-page">

      <div className="module-heading">

        <div className="eyebrow discovery-eyebrow">
          <Search size={15} />
          ACADEMIC RESEARCH ENGINE
        </div>

        <h1>Paper Discovery</h1>

        <p>
          Explore relevant scholarly literature across academic databases.
        </p>

      </div>

      <form
        className="search-panel"
        onSubmit={searchPapers}
      >

        <div className="research-search-bar">

          <Search size={22} />

          <input
            value={query}
            onChange={event => setQuery(event.target.value)}
            placeholder="Search research papers, topics or keywords..."
            maxLength={500}
            aria-label="Research topic"
            required
          />

          <button
            className="primary-button"
            disabled={loading}
            type="submit"
          >
            {loading
              ? <LoaderCircle size={18} className="spinning" />
              : <Search size={18} />
            }

            {loading ? 'Searching...' : 'Search papers'}
          </button>

        </div>

        <div className="filter-toolbar">

          <button
            type="button"
            className="text-button"
            onClick={() => setShowFilters(!showFilters)}
          >
            <Filter size={17} />
            Advanced filters

            {showFilters
              ? <ChevronUp size={16} />
              : <ChevronDown size={16} />
            }
          </button>

          <button
            type="button"
            className="text-button"
            onClick={resetFilters}
            disabled={loading}
          >
            <RotateCcw size={15} />
            Reset filters
          </button>

        </div>

        {showFilters && (

          <div className="filters-container">

            <div className="filter-grid">

              <label className="form-field">
                Papers to retrieve

                <select
                  value={limit}
                  onChange={e => setLimit(Number(e.target.value))}
                >
                  {[5, 10, 15, 20, 30, 50].map(number => (
                    <option key={number} value={number}>
                      {number} papers
                    </option>
                  ))}
                </select>
              </label>

              <label className="form-field">
                Sort by

                <select
                  value={sortBy}
                  onChange={e => setSortBy(e.target.value)}
                >
                  <option value="relevance">Relevance</option>
                  <option value="recent">Most recent</option>
                  <option value="citations">Most cited</option>
                </select>
              </label>

              <label className="form-field">
                From year

                <input
                  type="number"
                  min={1600}
                  max={2100}
                  placeholder="Any year"
                  value={yearFrom}
                  onChange={e => setYearFrom(e.target.value)}
                />
              </label>

              <label className="form-field">
                To year

                <input
                  type="number"
                  min={1600}
                  max={2100}
                  placeholder="Any year"
                  value={yearTo}
                  onChange={e => setYearTo(e.target.value)}
                />
              </label>

              <label className="form-field">
                Publisher

                <select
                  value={publisher}
                  onChange={e => setPublisher(e.target.value)}
                >
                  <option value="">All publishers</option>

                  {publishers.map(name => (
                    <option key={name} value={name}>
                      {name}
                    </option>
                  ))}
                </select>
              </label>

              <label className="checkbox-field">

                <input
                  type="checkbox"
                  checked={openAccess}
                  onChange={e => setOpenAccess(e.target.checked)}
                />

                Open-access papers only

              </label>

            </div>

            <div className="source-selector">

              <h3>
                <Database size={16} />
                Academic data sources
              </h3>

              {publisher && (
                <p className="muted">
                  Publisher-specific search uses OpenAlex.
                </p>
              )}

              <div className="source-chips">

                {sources.map(source => (

                  <label
                    key={source.name}
                    className={`source-chip ${
                      (publisher
                        ? source.name === 'OpenAlex'
                        : selectedSources.includes(source.name))
                        ? 'selected'
                        : ''
                    }`}
                  >

                    <input
                      type="checkbox"
                      disabled={
                        loading ||
                        Boolean(publisher) ||
                        source.configuration_status === 'credentials_required'
                      }
                      checked={
                        publisher
                          ? source.name === 'OpenAlex'
                          : selectedSources.includes(source.name)
                      }
                      onChange={() => toggleSource(source.name)}
                    />

                    {source.name}

                  </label>

                ))}

              </div>

            </div>

          </div>

        )}

      </form>

      {loading && (

        <div className="search-loading" role="status">

          <LoaderCircle size={38} className="spinning" />

          <h2>Searching academic databases</h2>

          <p>
            Retrieving papers, merging duplicates and ranking results...
          </p>

          <div className="loading-track">
            <div />
          </div>

        </div>

      )}

      {error && (
        <div className="warning-message">
          <TriangleAlert size={18} />
          {error}
        </div>
      )}

      {result && (

        <section className="search-results">

          <div className="section-heading">

            <div>
              <h2>Research results</h2>

              <p>
                {result.total_returned} papers returned in{' '}
                {result.execution_time} seconds
              </p>
            </div>

            <span className="neutral-badge">
              {result.total_unique} unique papers
            </span>

          </div>

          <div className="search-summary">

            <div>
              <span>Retrieved</span>
              <strong>{result.total_retrieved}</strong>
            </div>

            <div>
              <span>Unique</span>
              <strong>{result.total_unique}</strong>
            </div>

            <div>
              <span>Displayed</span>
              <strong>{result.total_returned}</strong>
            </div>

            <div>
              <span>Search time</span>
              <strong>{result.execution_time}s</strong>
            </div>

          </div>

          {result.errors.length > 0 && (
            <div className="warning-message">

              <TriangleAlert size={19} />

              <div>
                <strong>Academic source warnings</strong>

                {result.errors.map((message, index) => (
                  <p key={index}>{message}</p>
                ))}
              </div>

            </div>
          )}

          {result.papers.length === 0 && (
            <div className="discovery-empty">
              <Search size={38} />
              <h2>No papers returned</h2>
              <p>Try another topic or adjust your filters.</p>
            </div>
          )}

          {result.papers.map((paper, index) => (

            <PaperCard
              key={paper.paper_id}
              paper={paper}
              index={index}
            />

          ))}

        </section>

      )}

      {!loading && !result && !error && (

        <div className="discovery-empty">

          <div className="preview-icon">
            <BookOpen size={40} />
          </div>

          <h2>Start your research journey</h2>

          <p>
            Enter a research topic to discover relevant academic papers.
          </p>

        </div>

      )}

    </div>
  )
}
