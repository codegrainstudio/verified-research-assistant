import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { BookOpen, Search, CheckCircle2, Download, Loader2, ArrowDown, AlertTriangle } from 'lucide-react'
import api from '../services/api'

type Paper = {
  paper_id: string
  title: string
  authors: string[]
  year?: number | null
  abstract?: string
  doi?: string | null
  source: string
}
type RecordItem = {
  record_id: string
  paper: Paper
  status: 'eligible' | 'excluded' | 'manual_review'
  reasons: string[]
}
type Decision = { decision: '' | 'include' | 'exclude'; reason: string }
type Screening = {
  total_identified: number
  duplicates_removed: number
  total_screened: number
  eligible: number
  excluded: number
  manual_review: number
}
type Prepared = {
  session_id?: string
  status: string
  screening?: Screening
  review_records: RecordItem[]
  total_papers: number
  errors?: string[]
}
type Study = {
  record_id: string
  title: string
  authors: string[]
  year?: number | null
  doi?: string | null
  objective?: string | null
  methodology?: string | null
  dataset?: string | null
  findings?: string | null
  limitations?: string | null
  evidence_level: string
  extraction_status: string
  warnings?: string[]
}
type Flow = {
  records_identified: number
  duplicates_removed: number
  records_screened: number
  records_excluded: number
  studies_included: number
  studies_with_evidence: number
  studies_without_evidence: number
  exclusion_reasons: Record<string, number>
}
type Result = {
  status: string
  report: {
    title: string
    markdown_report: string
    flow: Flow
    comparison_matrix: { rows: Study[]; total_studies: number; studies_with_evidence: number; studies_without_evidence: number }
    total_tokens: number
    estimated_cost: number
    errors?: string[]
  }
  errors?: string[]
  total_tokens: number
  estimated_cost: number
}

const lines = (text: string) => text.split('\n').map(s => s.trim()).filter(Boolean)
const readable = (s: string) => s.replace(/_/g, ' ')
const doiLink = (doi: string) => 'https://doi.org/' + encodeURI(doi.replace(/^https?:\/\/doi\.org\//i, ''))

function errorMessage(error: unknown): string {
  const e = error as { response?: { data?: { detail?: unknown }; status?: number }; message?: string }
  const detail = e.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(x => String(x.msg ?? 'Invalid input')).join('; ')
  if (e.response?.status === 404) return 'Review session not found. Start a new screening if the session expired.'
  return e.message || 'The request could not be completed.'
}

function Warnings({ errors }: { errors?: string[] }) {
  const unique = [...new Set(errors ?? [])]
  if (!unique.length) return null
  return <div className="warning-message" role="status"><strong><AlertTriangle size={15} /> Research warnings</strong>
    <ul>{unique.map(e => <li key={e}>{e}</li>)}</ul>
  </div>
}

function Stats({ values }: { values: [string, number | string][] }) {
  return <div className="slr-stats">{values.map(([label, value]) =>
    <div className="slr-stat" key={label}><small>{label}</small><strong>{value}</strong></div>
  )}</div>
}

function ScreeningFlow({ flow }: { flow: Flow }) {
  return <section className="agentic-panel">
    <h2 className="section-heading">PRISMA-style screening flow</h2>
    <p className="muted">Counts describe the bounded candidate collection, not all records in the databases.</p>
    <div className="slr-flow">
      <div className="slr-flow-node">Records identified <strong>{flow.records_identified}</strong></div>
      <ArrowDown size={19} />
      <div className="slr-flow-stage"><div className="slr-flow-node">Records screened <strong>{flow.records_screened}</strong></div>
        <div className="slr-flow-note">Duplicates removed: {flow.duplicates_removed}</div></div>
      <ArrowDown size={19} />
      <div className="slr-flow-stage"><div className="slr-flow-node">Studies included <strong>{flow.studies_included}</strong></div>
        <div className="slr-flow-note">Records excluded: {flow.records_excluded}</div></div>
      <ArrowDown size={19} />
      <div className="slr-flow-stage"><div className="slr-flow-node">With evidence <strong>{flow.studies_with_evidence}</strong></div>
        <div className="slr-flow-note">Without evidence: {flow.studies_without_evidence}</div></div>
    </div>
    {Object.keys(flow.exclusion_reasons ?? {}).length > 0 && <details className="technical-details"><summary>Exclusion reasons</summary>
      <ul>{Object.entries(flow.exclusion_reasons).map(([reason, count]) => <li key={reason}>{reason}: {count}</li>)}</ul>
    </details>}
  </section>
}

function StudyMatrix({ rows }: { rows: Study[] }) {
  return <section className="agentic-panel">
    <h2 className="section-heading">Study comparison matrix</h2>
    <p className="muted">Extraction is abstract-based where available. Missing fields are not invented.</p>
    {!rows.length ? <p>No included studies.</p> : <div className="slr-study-list">
      {rows.map(row => <article className="slr-study-card" key={row.record_id}>
        <div className="slr-row">
          <span className="neutral-badge">{row.record_id}</span>
          <span className="neutral-badge">{readable(row.evidence_level)}</span>
          <span className={'status-badge ' + (row.extraction_status === 'extracted' ? 'success' : 'warning')}>{readable(row.extraction_status)}</span>
        </div>
        <h3>{row.title}</h3>
        <p className="muted">{row.authors?.join(', ')} {row.year ?? ''}</p>
        {row.doi && <a href={doiLink(row.doi)} target="_blank" rel="noreferrer">DOI: {row.doi}</a>}
        <dl className="slr-study-fields">
          {[
            ['Objective', row.objective],
            ['Methodology', row.methodology],
            ['Dataset', row.dataset],
            ['Limitations', row.limitations],
            ['Findings', row.findings],
          ].map(([label, value]) => <div className={label === 'Findings' ? 'slr-study-field slr-full' : 'slr-study-field'} key={label}>
            <dt>{label}</dt><dd>{value || 'Not available'}</dd>
          </div>)}
        </dl>
        {!!row.warnings?.length && <details className="technical-details"><summary>Extraction warnings ({row.warnings.length})</summary>
          <ul>{row.warnings.map((w, i) => <li key={i}>{w}</li>)}</ul>
        </details>}
      </article>)}
    </div>}
  </section>
}

// Present the main findings first; keep every other report section accessible.
// PDF / DOCX still receive the complete unmodified markdown_report.
function ReportPreview({ report }: { report: Result['report'] }) {
  type Block = { kind: 'line' | 'code' | 'table'; text: string }
  type Section = { heading: string; number: number; blocks: Block[] }
  const blocks: Block[] = []
  let fenced = false
  let buffer: string[] = []
  const flush = (kind: 'code' | 'table') => {
    if (buffer.length) blocks.push({ kind, text: buffer.join('\n') })
    buffer = []
  }
  for (const line of report.markdown_report.split('\n')) {
    if (line.trim().startsWith('```')) {
      if (fenced) {
        buffer.push(line)
        flush('code')
        fenced = false
      } else {
        flush('table')
        fenced = true
        buffer.push(line)
      }
    } else if (fenced || line.trim().startsWith('|')) {
      buffer.push(line)
    } else {
      flush('table')
      blocks.push({ kind: 'line', text: line })
    }
  }
  flush(fenced ? 'code' : 'table')

  const sections: Section[] = [{ heading: '', number: 0, blocks: [] }]
  const firstTitle = blocks.findIndex(b => b.kind === 'line' && b.text.trim())
  blocks.forEach((block, i) => {
    const heading = block.kind === 'line' ? block.text.match(/^#{1,6}\s+(.+)$/) : null
    if (i === firstTitle && block.kind === 'line' && (heading?.[1] ?? block.text).trim() === report.title.trim()) return
    const numbered = heading?.[1].match(/^(\d+)\.\s+(.+)$/)
    if (numbered) sections.push({ number: Number(numbered[1]), heading: numbered[2], blocks: [] })
    else sections[sections.length - 1].blocks.push(block)
  })

  function renderBlocks(items: Block[]) {
    return items.map((block, i) => {
      if (block.kind !== 'line') return <details className="technical-details" key={i}>
        <summary>{block.kind === 'code' ? 'Technical diagram source' : 'Original comparison matrix text'}</summary>
        <pre className="slr-raw-report">{block.text}</pre>
      </details>
      const heading = block.text.match(/^#{1,6}\s+(.+)$/)
      if (!block.text.trim()) return null
      if (heading) return <h4 key={i}>{heading[1]}</h4>
      const bullet = block.text.match(/^\s*[-*]\s+(.+)$/)
      const content = bullet?.[1] ?? block.text
      return <p key={i} className={bullet ? 'slr-report-bullet' : undefined}>
        {bullet && <span aria-hidden="true">• </span>}
        {content.split(/(\*\*[^*]+\*\*|https?:\/\/[^\s<>]+)/g).map((part, j) => {
          if (part.startsWith('**') && part.endsWith('**')) return <strong key={j}>{part.slice(2, -2)}</strong>
          if (/^https?:\/\//i.test(part)) return <a key={j} href={part} target="_blank" rel="noopener noreferrer">{part}</a>
          return part
        })}
      </p>
    })
  }

  const populated = sections.filter(section => section.heading || section.blocks.some(b => b.text.trim()))
  const primary = populated.filter(section => [8, 9, 10].includes(section.number))
  const supporting = populated.filter(section => ![8, 9, 10].includes(section.number))

  return <div className="slr-report">
    {primary.map((section, i) => <details className="technical-details slr-report-section" key={i} open={section.number === 8}>
      <summary>{section.number === 10 ? 'References' : section.heading}</summary>
      <div className="slr-report-section-body">{renderBlocks(section.blocks)}</div>
    </details>)}
    {!!supporting.length && <details className="technical-details slr-report-section" open={!primary.length}>
      <summary>{primary.length ? 'Complete methodology and supporting details' : 'Full report'}</summary>
      <div className="slr-report-section-body">
        {supporting.map((section, i) => <div key={i}>
          {section.heading && <h3>{section.number}. {section.heading}</h3>}
          {renderBlocks(section.blocks)}
        </div>)}
      </div>
    </details>}
  </div>
}

export default function LiteratureReview() {
  const [question, setQuestion] = useState('')
  const [query, setQuery] = useState('')
  const [yearFrom, setYearFrom] = useState('')
  const [yearTo, setYearTo] = useState('')
  const [inclusion, setInclusion] = useState('')
  const [exclusion, setExclusion] = useState('')
  const [limit, setLimit] = useState(10)
  const [openAccess, setOpenAccess] = useState(false)
  const [requireAbstract, setRequireAbstract] = useState(true)
  const [availableSources, setAvailableSources] = useState<string[]>([])
  const [sources, setSources] = useState<string[]>([])
  const [prepared, setPrepared] = useState<Prepared | null>(null)
  const [decisions, setDecisions] = useState<Record<string, Decision>>({})
  const [result, setResult] = useState<Result | null>(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const active = useRef(false)
  const reviewRef = useRef<HTMLElement>(null)
  const resultRef = useRef<HTMLDivElement>(null)

  // Database names come from the backend; no guessed identifiers.
  useEffect(() => {
    let live = true
    api.get('/research/sources').then(({ data }) => {
      if (!live) return
      const list: unknown = Array.isArray(data) ? data : data?.sources
      if (Array.isArray(list)) {
        const names = list.flatMap((item: unknown) => {
          if (typeof item === 'string') return [item]
          if (item && typeof item === 'object') {
            const x = item as { name?: unknown; source?: unknown; id?: unknown }
            const name = x.name ?? x.source ?? x.id
            return typeof name === 'string' ? [name] : []
          }
          return []
        })
        setAvailableSources([...new Set(names)])
      }
    }).catch(() => { /* Default source selection remains available. */ })
    return () => { live = false }
  }, [])

  useEffect(() => { if (prepared?.status === 'awaiting_human_review') reviewRef.current?.scrollIntoView({ behavior: 'auto', block: 'start' }) }, [prepared])
  useEffect(() => { if (result) resultRef.current?.scrollIntoView({ behavior: 'auto', block: 'start' }) }, [result])

  const records = prepared?.review_records ?? []
  const decided = records.filter(r => decisions[r.record_id]?.decision && decisions[r.record_id]?.reason.trim()).length
  const included = records.filter(r => decisions[r.record_id]?.decision === 'include').length
  const locked = Boolean(busy || (prepared?.status === 'awaiting_human_review' && !result))
  const changeDecision = (id: string, patch: Partial<Decision>) =>
    setDecisions(prev => ({ ...prev, [id]: { ...(prev[id] ?? { decision: '', reason: '' }), ...patch } }))

  async function prepare(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (active.current || locked) return
    setError('')
    if (!question.trim() || !query.trim() || !Number.isInteger(limit) || limit < 1 || limit > 50 || (yearFrom && yearTo && Number(yearFrom) > Number(yearTo))) {
      setError('Enter a research question, search query and valid year range / limit.')
      return
    }
    active.current = true
    setBusy('Searching and screening academic records…')
    setPrepared(null)
    setDecisions({})
    setResult(null)
    try {
      const { data } = await api.post<Prepared>('/slr/prepare', {
        protocol: {
          research_question: question.trim(), search_query: query.trim(),
          year_from: yearFrom ? Number(yearFrom) : null, year_to: yearTo ? Number(yearTo) : null,
          open_access_only: openAccess, require_abstract: requireAbstract,
          inclusion_criteria: lines(inclusion), exclusion_criteria: lines(exclusion),
        },
        limit, sources: sources.length ? sources : null,
      })
      setPrepared(data)
      if (data.status === 'awaiting_human_review' && !data.session_id) setError('The server did not return a review session ID.')
    } catch (e) { setError(errorMessage(e)) }
    finally { active.current = false; setBusy('') }
  }

  async function complete() {
    if (active.current || !prepared?.session_id || result || !records.length || decided !== records.length) return
    setError('')
    active.current = true
    setBusy('Extracting study evidence and generating the literature review…')
    try {
      const { data } = await api.post<Result>('/slr/' + encodeURIComponent(prepared.session_id) + '/complete', {
        human_decisions: records.map(r => ({ record_id: r.record_id, decision: decisions[r.record_id].decision, reason: decisions[r.record_id].reason.trim() })),
      })
      if (!data.report) throw new Error('No report was returned by the server.')
      setResult(data)
    } catch (e) { setError(errorMessage(e)) }
    finally { active.current = false; setBusy('') }
  }

  async function download(format: 'pdf' | 'docx') {
    if (!result || active.current) return
    active.current = true
    setBusy('Preparing download…')
    setError('')
    try {
      const { data } = await api.post('/export/document', {
        title: result.report.title, content: result.report.markdown_report, file_format: format,
      }, { responseType: 'blob' })
      const url = URL.createObjectURL(data)
      const a = document.createElement('a')
      a.href = url
      a.download = 'Systematic_Literature_Review.' + format
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (e) { setError(errorMessage(e)) }
    finally { active.current = false; setBusy('') }
  }

  function reset() {
    if (active.current) return
    if (prepared?.status === 'awaiting_human_review' && !result && !window.confirm('Discard this local review and start again?')) return
    setPrepared(null); setResult(null); setDecisions({}); setError('')
  }

  return <div className="slr-page">
    <style>{`
      .slr-page{display:grid;grid-template-columns:minmax(0,1fr);gap:24px;min-width:0;width:100%;max-width:100%;overflow-wrap:anywhere;box-sizing:border-box}
      .slr-page *, .slr-page *::before, .slr-page *::after{box-sizing:border-box}
      .slr-page .agentic-panel,.slr-page .report-content,.slr-page [data-results],.slr-page .slr-fields>*,.slr-page .slr-row>*{min-width:0;max-width:100%}
      .slr-page button{white-space:normal;max-width:100%}
      .slr-page h2{margin-bottom:8px}
      .slr-page .slr-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:16px}
      .slr-page label.slr-field{display:grid;gap:8px;font-size:13px;font-weight:600}
      .slr-page .slr-input{width:100%;box-sizing:border-box;background:transparent;color:inherit;border:1px solid #42627a;border-radius:9px;padding:12px;font:inherit}
      .slr-page textarea.slr-input{min-height:90px;resize:vertical}
      .slr-page .slr-input:focus{outline:2px solid #00b7d8;outline-offset:2px}
      .slr-page select.slr-input option{background:Canvas;color:CanvasText}
      .slr-page .slr-full{grid-column:1/-1}
      .slr-page .slr-row{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
      .slr-page .slr-row label{display:flex;gap:7px;align-items:center}
      .slr-page input[type=checkbox]{accent-color:#00b7d8}
      .slr-page .slr-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,120px),1fr));gap:12px;margin:16px 0}
      .slr-page .slr-stat,.slr-page .slr-record,.slr-page .slr-flow-node,.slr-page .slr-flow-note{border:1px solid #42627a;border-radius:12px;padding:16px}
      .slr-page .slr-stat{display:grid;gap:8px}
      .slr-page .slr-stat strong{font-size:23px;color:#00b7d8}
      .slr-page .slr-record{margin:12px 0;display:grid;gap:12px;overflow-wrap:anywhere}
      .slr-page .slr-record h3{margin:0;font-size:17px}
      .slr-page .slr-record p{margin:0;line-height:1.65}
      .slr-page .slr-flow{display:grid;justify-items:center;gap:12px;padding:20px 0}
      .slr-page .slr-flow-stage{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px;width:min(600px,100%)}
      .slr-page .slr-flow-node{min-width:0;display:grid;gap:8px;text-align:center;background:#00b7d812}
      .slr-page .slr-flow-node strong{font-size:24px;color:#00b7d8}
      .slr-page .slr-flow-note{font-size:13px;align-content:center}
      .slr-page .slr-study-list{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;margin-top:18px}
      .slr-page .slr-study-card{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;border:1px solid #42627a;border-radius:12px;padding:clamp(12px,2vw,20px)}
      .slr-page .slr-study-card h3,.slr-page .slr-study-card p{margin:0}
      .slr-page .slr-study-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:12px;margin:0}
      .slr-page .slr-study-field{min-width:0;border:1px solid #42627a;border-radius:9px;padding:12px;background:#00b7d807}
      .slr-page .slr-study-field dt{font-size:13px;font-weight:700;color:#00b7d8;margin-bottom:8px}
      .slr-page .slr-study-field dd{margin:0;line-height:1.65;font-size:13px;overflow-wrap:anywhere}
      .slr-page .slr-report{min-width:0;max-width:100%;overflow-wrap:anywhere;line-height:1.8}
      .slr-page .slr-report h3{margin:22px 0 8px}
      .slr-page .slr-report h4{margin:16px 0 8px;font-weight:600}
      .slr-page .slr-report-section{margin:12px 0;min-width:0;max-width:100%}
      .slr-page .slr-report-section>summary{cursor:pointer;font-weight:600;padding:4px 0}
      .slr-page .slr-report-section-body{padding-top:14px;min-width:0;overflow-wrap:anywhere}
      .slr-page .slr-report-bullet{padding-left:12px}
      .slr-page .slr-report p{margin:0 0 12px;white-space:pre-wrap}
      .slr-page .slr-raw-report{white-space:pre-wrap;overflow-wrap:anywhere;max-width:100%;font-size:12px}
      .slr-page a{color:#00b7d8;text-decoration:underline}
      .slr-page button:disabled{opacity:.55;cursor:not-allowed}
      .slr-page section,.slr-page [data-results]{scroll-margin-top:90px}
      @media(max-width:650px){.slr-page .slr-fields,.slr-page .slr-flow-stage{grid-template-columns:1fr}}
      @media(prefers-reduced-motion:reduce){.slr-page .spinning{animation:none}}
    `}</style>
    <header className="module-heading">
      <div className="eyebrow discovery-eyebrow"><BookOpen size={16} /> SYSTEMATIC REVIEW</div>
      <h1>Literature Review</h1>
      <p>Define a transparent protocol, screen studies and build an evidence-grounded review.</p>
    </header>
    <section className="agentic-panel">
      <h2 className="section-heading">1. Research protocol</h2>
      <p className="muted">Screening uses a limited collection of academic search results. Human decisions are required before synthesis.</p>
      <form onSubmit={prepare}>
        <fieldset disabled={locked} style={{ border: 0, padding: 0, margin: '18px 0', minWidth: 0 }}>
          <div className="slr-fields">
            <label className="slr-field slr-full">Research question<textarea className="slr-input" required value={question} onChange={e => setQuestion(e.target.value)} placeholder="How does multi-agent AI improve evidence-grounded fact-checking?" /></label>
            <label className="slr-field slr-full">Search query<input className="slr-input" required value={query} onChange={e => setQuery(e.target.value)} placeholder="multi-agent AI fact checking evidence retrieval" /></label>
            <label className="slr-field">Publication year from<input className="slr-input" type="number" min={1900} max={2100} value={yearFrom} onChange={e => setYearFrom(e.target.value)} placeholder="2020" /></label>
            <label className="slr-field">Publication year to<input className="slr-input" type="number" min={1900} max={2100} value={yearTo} onChange={e => setYearTo(e.target.value)} placeholder="2026" /></label>
            <label className="slr-field">Inclusion criteria (one per line)<textarea className="slr-input" value={inclusion} onChange={e => setInclusion(e.target.value)} placeholder="Studies evaluating multi-agent fact-checking" /></label>
            <label className="slr-field">Exclusion criteria (one per line)<textarea className="slr-input" value={exclusion} onChange={e => setExclusion(e.target.value)} placeholder="Unrelated application domains" /></label>
            <label className="slr-field">Maximum candidate papers (1–50)<input className="slr-input" required type="number" min={1} max={50} value={limit} onChange={e => setLimit(Number(e.target.value))} /></label>
            <div className="slr-row"><label><input type="checkbox" checked={openAccess} onChange={e => setOpenAccess(e.target.checked)} /> Open access only</label><label><input type="checkbox" checked={requireAbstract} onChange={e => setRequireAbstract(e.target.checked)} /> Require abstract</label></div>
            <div className="slr-full"><strong>Academic sources</strong><p className="muted">No selection means all configured databases.</p>
              <div className="slr-row">{availableSources.map(name => <label key={name}><input type="checkbox" checked={sources.includes(name)} onChange={e => setSources(prev => e.target.checked ? [...prev, name] : prev.filter(s => s !== name))} />{name}</label>)}</div>
            </div>
          </div>
        </fieldset>
        <div className="slr-row"><button className="primary-button" type="submit" disabled={locked}><Search size={17} /> Prepare review</button>
          {prepared && <button className="secondary-button" type="button" disabled={Boolean(busy)} onClick={reset}>Start new review</button>}</div>
      </form>
    </section>
    {busy && <div className="agentic-panel slr-row" role="status"><Loader2 className="spinning" size={22} />{busy} This may take several minutes.</div>}
    {error && <div className="warning-message" role="alert">{error}</div>}
    {prepared && !result && <>
      <Warnings errors={prepared.errors} />
      {prepared.status !== 'awaiting_human_review' ? <section className="agentic-panel"><h2>{readable(prepared.status)}</h2><p>No papers available for human screening. Try another query or check the source warnings.</p></section> :
      <section className="agentic-panel" ref={reviewRef}>
        <h2 className="section-heading">2. Human screening review</h2>
        <p className="muted">Preliminary AI recommendations are not final decisions. Review every record and enter a reason before approval.</p>
        {prepared.screening && <Stats values={ [['Screened', prepared.screening.total_screened], ['Eligible', prepared.screening.eligible], ['Excluded', prepared.screening.excluded], ['Manual review', prepared.screening.manual_review]] } />}
        <Stats values={ [['Reviewed', decided + ' / ' + records.length], ['Marked include', included]] } />
        <fieldset disabled={Boolean(busy)} style={{ border: 0, padding: 0, margin: 0, minWidth: 0 }}>
          {records.map(record => <article className="slr-record" key={record.record_id}>
            <div className="slr-row"><span className="neutral-badge">{record.record_id}</span><span className={'status-badge ' + (record.status === 'eligible' ? 'success' : 'warning')}>{readable(record.status)}</span><span className="muted">{record.paper.source} · {record.paper.year ?? 'Year unavailable'}</span></div>
            <h3>{record.paper.title}</h3>
            <p className="muted">{record.paper.authors?.join(', ') || 'Authors unavailable'}</p>
            {record.paper.doi && <a href={doiLink(record.paper.doi)} target="_blank" rel="noreferrer">{record.paper.doi}</a>}
            <ul>{(record.reasons ?? []).map((reason, i) => <li key={i}>{reason}</li>)}</ul>
            <details className="technical-details"><summary>Read abstract</summary><p>{record.paper.abstract || 'Abstract unavailable.'}</p></details>
            <div className="slr-fields">
              <label className="slr-field">Your decision<select className="slr-input" value={decisions[record.record_id]?.decision ?? ''} onChange={e => changeDecision(record.record_id, { decision: e.target.value as Decision['decision'] })}><option value="">Choose a decision</option><option value="include">Include study</option><option value="exclude">Exclude study</option></select></label>
              <label className="slr-field">Reason<input className="slr-input" value={decisions[record.record_id]?.reason ?? ''} onChange={e => changeDecision(record.record_id, { reason: e.target.value })} placeholder="Explain your decision" /></label>
            </div>
          </article>)}
        </fieldset>
        <button className="primary-button" disabled={Boolean(busy) || !prepared.session_id || !records.length || decided !== records.length} onClick={complete}><CheckCircle2 size={17} /> Approve screening and generate review</button>
      </section>}
    </>}
    {result && <div data-results ref={resultRef} style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: 24, minWidth: 0 }}>
      <section className="agentic-panel"><h2 className="section-heading">3. Literature review results</h2>
        <span className={'status-badge ' + (result.status === 'completed' ? 'success' : 'warning')}>{readable(result.status)}</span>
        <Stats values={ [['Included studies', result.report.comparison_matrix.total_studies], ['With evidence', result.report.comparison_matrix.studies_with_evidence], ['LLM tokens', result.total_tokens], ['Estimated cost', '$' + Number(result.estimated_cost).toFixed(6)]] } />
        <Warnings errors={[...(result.errors ?? []), ...(result.report.errors ?? [])]} />
      </section>
      <ScreeningFlow flow={result.report.flow} />
      <StudyMatrix rows={result.report.comparison_matrix.rows} />
      <section className="agentic-panel"><h2 className="section-heading">Final literature review</h2>
        <p className="muted">Read the limitations and verify the original publications before academic use.</p>
        <div className="slr-row" style={{ margin: '16px 0' }}><button className="primary-button" disabled={Boolean(busy)} onClick={() => download('pdf')}><Download size={16} /> Download PDF</button><button className="secondary-button" disabled={Boolean(busy)} onClick={() => download('docx')}><Download size={16} /> Download Word</button></div>
        <div className="report-content"><h2>{result.report.title}</h2>
          <ReportPreview report={result.report} />
        </div>
      </section>
    </div>}
  </div>
}
