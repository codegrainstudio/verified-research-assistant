import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ShieldCheck, Search, Copy, Download, LoaderCircle, ExternalLink, CheckCircle2, AlertTriangle } from 'lucide-react'
import { toast } from 'sonner'
import { useSearchParams } from 'react-router-dom'
import api from '../services/api'

type Author = {
  given_name?: string | null
  family_name?: string | null
  literal_name?: string | null
  display_name?: string | null
  raw_name?: string | null
  orcid?: string | null
}
type Metadata = {
  title: string
  doi: string
  authors: Author[]
  year?: number | null
  journal?: string | null
  publisher?: string | null
  volume?: string | null
  issue?: string | null
  pages?: string | null
  publication_type?: string | null
  publication_date?: string | null
}
type Lookup = { source: string; status: string; metadata?: Metadata | null; errors?: string[] }
type Comparison = {
  field: string
  crossref_value: string | null
  openalex_value: string | null
  status: string
  explanation: string
}
type Verification = {
  doi: string
  status: string
  crossref: Lookup
  openalex: Lookup
  comparisons: Comparison[]
  matched_fields: number
  conflicting_fields: number
  variation_fields: number
  missing_fields: number
  verified_at: string
  errors: string[]
}
type Integrity = {
  doi: string
  status: string
  checked_sources: string[]
  notices: Record<string, unknown>[]
  errors: string[]
  checked_at: string
  safe_to_use_as_evidence: boolean
}
type Style = 'apa' | 'ieee' | 'bibtex'

const labels: Record<Style, string> = { apa: 'APA', ieee: 'IEEE', bibtex: 'BibTeX' }
const readable = (s: string) => s.replace(/_/g, ' ')
const normalize = (s: string) => s.trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, '').replace(/^doi:\s*/i, '').trim()
const doiUrl = (doi: string) => 'https://doi.org/' + encodeURI(doi)
const authorName = (a: Author) => a.raw_name || a.literal_name || [a.given_name, a.family_name].filter(Boolean).join(' ') || a.display_name || 'Name unavailable'

function message(error: unknown) {
  const e = error as { response?: { data?: { detail?: unknown } }; message?: string }
  const detail = e.response?.data?.detail
  return typeof detail === 'string' ? detail : e.message || 'Request failed.'
}
function tone(value: string) {
  if (['verified', 'found', 'match', 'no_issues_found'].includes(value)) return 'success'
  if (['conflict', 'conflicting', 'retracted', 'withdrawn'].includes(value)) return 'danger'
  return 'warning'
}
function Badge({ value }: { value: string }) {
  return <span className={'status-badge ' + tone(value)}>{readable(value)}</span>
}
function Warnings({ errors }: { errors: string[] }) {
  const list = [...new Set(errors.filter(Boolean))]
  return list.length ? <div className="warning-message"><strong><AlertTriangle size={15}/> Warnings</strong><ul>{list.map(e => <li key={e}>{e}</li>)}</ul></div> : null
}
function valueText(v: unknown): string {
  if (v == null || v === '') return 'Not available'
  if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') return String(v)
  if (Array.isArray(v)) return v.map(valueText).join('; ')
  return JSON.stringify(v)
}

// Accept text or a structured citation payload; never manufacture a citation.
function citationText(data: unknown): string {
  if (typeof data === 'string') return data.trim()
  if (Array.isArray(data)) return data.map(citationText).filter(Boolean).join('\n\n')
  if (data && typeof data === 'object') {
    const d = data as Record<string, unknown>
    for (const key of ['citation', 'formatted_citation', 'formatted', 'text', 'content', 'bibliography', 'citations', 'bibtex', 'result']) {
      if (key in d) {
        const text = citationText(d[key])
        if (text) return text
      }
    }
  }
  return ''
}

export default function CitationVerifier() {
  const [params] = useSearchParams()
  const [input, setInput] = useState(params.get('doi') ?? '')
  const [verified, setVerified] = useState<Verification | null>(null)
  const [integrity, setIntegrity] = useState<Integrity | null>(null)
  const [errors, setErrors] = useState<string[]>([])
  const [style, setStyle] = useState<Style>('apa')
  const [citation, setCitation] = useState('')
  const [busy, setBusy] = useState('')
  const active = useRef(false)
  const results = useRef<HTMLDivElement>(null)

  const metadata = verified?.crossref.metadata ?? verified?.openalex.metadata
  const canGenerate = verified?.status === 'verified'
  const integrityClear = integrity?.status === 'no_issues_found' && integrity.safe_to_use_as_evidence
  const inputChanged = !!verified && normalize(input).toLowerCase() !== verified.doi.toLowerCase()
  const disabled = !canGenerate || !integrityClear || inputChanged || !!busy

  async function verify(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (active.current) return
    const doi = normalize(input)
    if (!/^10\.\d{4,9}\/\S+$/i.test(doi)) {
      setErrors(['Enter a valid DOI or DOI URL.'])
      return
    }
    active.current = true
    setBusy('Checking metadata and publication integrity…')
    setVerified(null); setIntegrity(null); setCitation(''); setErrors([])
    setInput(doi)
    try {
      const [v, i] = await Promise.allSettled([
        api.post<Verification>('/citations/verify', { doi }),
        api.post<Integrity>('/integrity/check', { doi }),
      ])
      const failures: string[] = []
      if (v.status === 'fulfilled') setVerified(v.value.data)
      else failures.push('Metadata verification: ' + message(v.reason))
      if (i.status === 'fulfilled') setIntegrity(i.value.data)
      else failures.push('Integrity check: ' + message(i.reason))
      setErrors(failures)
      window.setTimeout(() => results.current?.scrollIntoView({ behavior: 'auto', block: 'start' }), 100)
    } finally { active.current = false; setBusy('') }
  }

  async function generate() {
    if (active.current || disabled || !verified) return
    active.current = true
    setBusy('Generating ' + labels[style] + ' citation…')
    setCitation(''); setErrors([])
    try {
      const { data } = await api.post('/citations/generate', { doi: verified.doi, style, output_format: 'plain' })
      const text = citationText(data)
      if (!text) throw new Error('The API returned an unrecognized citation response. Please check the server response.')
      setCitation(text)
    } catch (e) { setErrors([message(e)]) }
    finally { active.current = false; setBusy('') }
  }

  async function copy() {
    try { await navigator.clipboard.writeText(citation); toast.success('Citation copied') }
    catch { toast.error('Copy failed. Select the citation text and copy it manually.') }
  }
  async function download() {
    if (active.current || disabled || !verified) return
    active.current = true; setBusy('Preparing BibTeX…'); setErrors([])
    try {
      const { data } = await api.post('/export/bibtex', { dois: [verified.doi] }, { responseType: 'blob' })
      const url = URL.createObjectURL(data)
      const link = document.createElement('a')
      link.href = url; link.download = 'references.bib'
      document.body.appendChild(link); link.click(); link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (e) { setErrors([message(e)]) }
    finally { active.current = false; setBusy('') }
  }

  return <div className="citation-page">
    <style>{`
      .citation-page{display:grid;grid-template-columns:minmax(0,1fr);gap:24px;min-width:0;max-width:100%;overflow-wrap:anywhere}
      .citation-page *{box-sizing:border-box}
      .citation-page .agentic-panel,.citation-page [data-citation-results]{min-width:0;max-width:100%}
      .citation-page .cv-row{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
      .citation-page .cv-form{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:end;margin-top:20px}
      .citation-page .cv-form label{display:grid;gap:8px;font-size:13px;font-weight:600;min-width:0}
      .citation-page .cv-input{width:100%;border:1px solid #42627a;border-radius:9px;color:inherit;background:transparent;padding:12px;min-height:46px;font:inherit}
      .citation-page .cv-input:focus{outline:2px solid #00b7d8;outline-offset:2px}
      .citation-page .cv-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px;margin-top:16px}
      .citation-page .cv-card{border:1px solid #42627a;border-radius:12px;padding:16px;display:grid;gap:10px;min-width:0}
      .citation-page .cv-card p,.citation-page .cv-card h3{margin:0}
      .citation-page .cv-stat{display:grid;gap:8px;border:1px solid #42627a;border-radius:10px;padding:14px}
      .citation-page .cv-stat strong{font-size:24px;color:#00b7d8}
      .citation-page .cv-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,120px),1fr));gap:12px;margin:16px 0}
      .citation-page .cv-meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:12px;margin:16px 0}
      .citation-page .cv-meta dt{font-size:12px;opacity:.78;margin-bottom:5px}
      .citation-page .cv-meta dd{margin:0;line-height:1.5}
      .citation-page .cv-comparison{border:1px solid #42627a;border-radius:10px;padding:14px;margin-top:10px}
      .citation-page .cv-compare-values{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:12px;margin:12px 0}
      .citation-page .cv-compare-values>div{background:#00b7d809;padding:12px;border-radius:8px;min-width:0}
      .citation-page .cv-compare-values small{display:block;opacity:.75;margin-bottom:5px}
      .citation-page .cv-output{white-space:pre-wrap;overflow-wrap:anywhere;max-width:100%;border:1px solid #42627a;border-radius:10px;padding:18px;line-height:1.7;margin:16px 0;user-select:text}
      .citation-page .cv-style{border:1px solid #42627a;border-radius:8px;background:transparent;color:inherit;padding:10px 18px;cursor:pointer;font-weight:600}
      .citation-page .cv-style[aria-pressed=true]{border-color:#00b7d8;background:#00b7d818;color:#00b7d8}
      .citation-page a{color:#00b7d8;text-decoration:underline}
      .citation-page button:disabled{opacity:.5;cursor:not-allowed}
      .citation-page [data-citation-results]{display:grid;grid-template-columns:minmax(0,1fr);gap:24px;scroll-margin-top:90px}
      @media(max-width:650px){.citation-page .cv-form{grid-template-columns:minmax(0,1fr)}}
      @media(prefers-reduced-motion:reduce){.citation-page .spinning{animation:none}}
    `}</style>
    <header className="module-heading">
      <div className="eyebrow discovery-eyebrow"><ShieldCheck size={16}/> CITATION INTELLIGENCE</div>
      <h1>Citation Verifier</h1>
      <p>Cross-check publication metadata, identify integrity notices and generate verified bibliographic citations.</p>
    </header>
    <section className="agentic-panel">
      <h2>Verify a publication</h2>
      <p className="muted">Enter a DOI to compare registered metadata in Crossref and OpenAlex.</p>
      <form className="cv-form" onSubmit={verify}>
        <label>DOI or DOI URL
          <input className="cv-input" value={input} onChange={e => {setInput(e.target.value);setCitation('')}} placeholder="10.1038/nature14539" required disabled={!!busy}/>
        </label>
        <button className="primary-button" type="submit" disabled={!!busy}><Search size={17}/> Verify publication</button>
      </form>
    </section>
    {busy && <div className="agentic-panel cv-row" role="status"><LoaderCircle className="spinning" size={19}/>{busy}</div>}
    <Warnings errors={errors}/>
    {(verified || integrity) && <div data-citation-results ref={results}>
      {inputChanged && <div className="warning-message">The displayed results belong to the previous DOI. Verify the new DOI before generating a citation.</div>}
      <section className="agentic-panel">
        <h2>Verification overview</h2>
        <div className="cv-grid">
          <div className="cv-card"><div className="cv-row"><ShieldCheck size={18}/><strong>Citation metadata</strong></div>
            {verified ? <Badge value={verified.status}/> : <Badge value="unavailable"/>}
            <p className="muted">Metadata agreement does not establish scientific correctness.</p>
          </div>
          <div className="cv-card"><div className="cv-row"><CheckCircle2 size={18}/><strong>Publication integrity</strong></div>
            {integrity ? <Badge value={integrity.status}/> : <Badge value="unknown"/>}
            <p className="muted">{integrityClear ? 'No issues found in the checked sources; not a guarantee of validity.' : 'Review the integrity results before using this publication.'}</p>
          </div>
        </div>
        {verified && <div className="cv-stats">
          {[['Matched',verified.matched_fields],['Conflicts',verified.conflicting_fields],['Variations',verified.variation_fields],['Missing',verified.missing_fields]].map(([label, count]) => <div className="cv-stat" key={label}><small>{label}</small><strong>{count}</strong></div>)}
        </div>}
        {verified && <div className="cv-row">{[verified.crossref,verified.openalex].map(s => <span key={s.source} className="cv-row">{s.source} <Badge value={s.status}/></span>)}</div>}
        <Warnings errors={[...(verified?.errors ?? []), ...(verified?.crossref.errors ?? []), ...(verified?.openalex.errors ?? []), ...(integrity?.errors ?? [])]}/>
      </section>
      {metadata && <section className="agentic-panel">
        <div className="cv-row"><h2>Registered publication</h2><span className="neutral-badge">{verified?.crossref.metadata ? 'Crossref metadata' : 'OpenAlex metadata'}</span></div>
        <h3>{metadata.title}</h3>
        <p>{metadata.authors?.map(authorName).join(', ') || 'Authors unavailable'}</p>
        <a href={doiUrl(metadata.doi)} target="_blank" rel="noopener noreferrer">{metadata.doi} <ExternalLink size={13}/></a>
        <dl className="cv-meta">
          {[['Year',metadata.year],['Journal',metadata.journal],['Publisher',metadata.publisher],['Volume',metadata.volume],['Issue',metadata.issue],['Pages',metadata.pages],['Publication date',metadata.publication_date],['Type',metadata.publication_type]].map(([name,value]) => <div key={name}><dt>{name}</dt><dd>{valueText(value)}</dd></div>)}
        </dl>
        <details className="technical-details"><summary>Author details and identifiers</summary>
          {[verified?.crossref,verified?.openalex].filter(Boolean).map(s => <div key={s?.source}><h4>{s?.source}</h4><ol>{s?.metadata?.authors?.map((a,i) => <li key={i}>{authorName(a)}{a.orcid && <span className="muted"> — ORCID: {a.orcid}</span>}</li>)}</ol></div>)}
        </details>
      </section>}
      {integrity && <section className="agentic-panel">
        <div className="cv-row"><h2>Publication integrity</h2><Badge value={integrity.status}/></div>
        <p className="muted">Checked sources: {integrity.checked_sources?.join(', ') || 'None reported'}</p>
        {integrity.notices?.length ? integrity.notices.map((notice,i) => <div className="cv-comparison" key={i}>
          <strong>Notice {i+1}</strong><dl className="cv-meta">{Object.entries(notice).map(([key,value]) => <div key={key}><dt>{readable(key)}</dt><dd>{valueText(value)}</dd></div>)}</dl>
        </div>) : <p>{integrityClear ? 'No retraction or correction notices found by the current check.' : 'No notices returned; integrity is not established.'}</p>}
        <p className="muted">Checked at: {integrity.checked_at ? new Date(integrity.checked_at).toLocaleString() : 'Unavailable'}</p>
      </section>}
      <section className="agentic-panel">
        <h2>Generate citation</h2>
        <p className="muted">Choose a citation style. Formatting is generated by the backend citation service.</p>
        {(!canGenerate || !integrityClear || inputChanged) && <div className="warning-message">Citation generation requires verified metadata and a completed integrity check with no issues found for the current DOI.</div>}
        <div className="cv-row" style={{margin:'16px 0'}}>
          {(Object.keys(labels) as Style[]).map(item => <button type="button" key={item} className="cv-style" aria-pressed={style===item} disabled={!!busy} onClick={() => {setStyle(item);setCitation('')}}>{labels[item]}</button>)}
        </div>
        <div className="cv-row">
          <button className="primary-button" disabled={disabled} onClick={generate}>Generate {labels[style]}</button>
          <button className="secondary-button" disabled={disabled} onClick={download}><Download size={16}/> Download BibTeX</button>
        </div>
        {citation && <><div className="cv-output">{citation}</div><button className="secondary-button" onClick={copy}><Copy size={16}/> Copy citation</button></>}
      </section>
      {verified && <section className="agentic-panel">
        <details className="technical-details">
          <summary>Field-by-field verification details ({verified.comparisons?.length ?? 0})</summary>
          {(verified.comparisons ?? []).map((c,i) => <article className="cv-comparison" key={i}>
            <div className="cv-row"><strong>{readable(c.field)}</strong><Badge value={c.status}/></div>
            <div className="cv-compare-values"><div><small>Crossref</small>{valueText(c.crossref_value)}</div><div><small>OpenAlex</small>{valueText(c.openalex_value)}</div></div>
            <p className="muted">{c.explanation}</p>
          </article>)}
          <p className="muted">Verified at: {verified.verified_at ? new Date(verified.verified_at).toLocaleString() : 'Unavailable'}</p>
        </details>
      </section>}
    </div>}
  </div>
}
