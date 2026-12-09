import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { BookOpen, Search, RefreshCw, Bookmark, ExternalLink, Pencil, Trash2, Download, ShieldCheck, LoaderCircle, X, Check } from 'lucide-react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import api from '../services/api'

type Paper = {
  paper_id: string
  title: string
  authors: string[]
  year?: number | null
  citation_count?: number | null
  citation_count_source?: string | null
  abstract?: string
  doi?: string | null
  url?: string | null
  pdf_url?: string | null
  source?: string
  journal?: string | null
  publisher?: string | null
  [key: string]: unknown
}
type Reference = {
  reference_id: string
  paper: Paper
  notes?: string | null
  tags: string[]
  saved_at?: string
  updated_at?: string
}
type LibraryResponse = { total: number; references: Reference[] }
type Editor = { record: Reference; notes: string; tags: string }

const endpoint = '/library/references'
const normalizeDoi = (value?: string | null) => (value ?? '').trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, '').replace(/^doi:\s*/i, '')
function url(value?: string | null) {
  if (!value) return undefined
  try {
    const parsed = new URL(value)
    return ['http:', 'https:'].includes(parsed.protocol) ? parsed.href : undefined
  } catch { return undefined }
}
function paperUrl(paper: Paper) {
  const doi = normalizeDoi(paper.doi)
  return doi ? 'https://doi.org/' + encodeURI(doi) : url(paper.url)
}
function errorMessage(error: unknown) {
  const e = error as { response?: { data?: { detail?: unknown } }; message?: string }
  const detail = e.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(x => String(x.msg ?? 'Invalid input')).join('; ')
  return e.message || 'Request failed.'
}
function dateLabel(value?: string) {
  if (!value) return 'Unavailable'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString()
}

export default function ResearchLibrary() {
  const [records, setRecords] = useState<Reference[]>([])
  const [query, setQuery] = useState('')
  const [appliedQuery, setAppliedQuery] = useState('')
  const [tag, setTag] = useState('')
  const [sort, setSort] = useState<'saved' | 'most_cited'>('saved')
  const [knownTags, setKnownTags] = useState<string[]>([])
  const [total, setTotal] = useState(0)
  const [selected, setSelected] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [editor, setEditor] = useState<Editor | null>(null)
  const [confirmDelete, setConfirmDelete] = useState<Reference | null>(null)
  const requestId = useRef(0)
  const active = useRef(false)

  async function load(search = '', filterTag = '') {
    const id = ++requestId.current
    setLoading(true); setError('')
    try {
      const { data } = await api.get<LibraryResponse>(endpoint, {
        params: { ...(search ? { query: search } : {}), ...(filterTag ? { tag: filterTag } : {}) },
      })
      if (!Array.isArray(data.references)) throw new Error('Unexpected library response.')
      if (id !== requestId.current) return
      setRecords(data.references)
      setTotal(data.total ?? data.references.length)
      setSelected([])
      const found = data.references.flatMap(r => r.tags ?? [])
      setKnownTags(prev => [...new Set(!search && !filterTag ? found : [...prev, ...found])].sort())
    } catch (e) {
      if (id === requestId.current) setError(errorMessage(e))
    } finally {
      if (id === requestId.current) setLoading(false)
    }
  }

  useEffect(() => {
    void load()
    return () => { requestId.current += 1 }
  }, [])

  function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setAppliedQuery(query.trim())
    void load(query.trim(), tag)
  }

  const displayRecords = sort === 'most_cited'
    ? [...records].sort((a, b) => {
        const count = (p: Paper) => typeof p.citation_count === 'number' && Number.isFinite(p.citation_count) && p.citation_count >= 0 ? p.citation_count : -1
        return count(b.paper) - count(a.paper)
      })
    : records
  const selectedRecords = records.filter(r => selected.includes(r.reference_id))
  const selectedDois = [...new Set(selectedRecords.map(r => normalizeDoi(r.paper.doi)).filter(Boolean))]
  const missingDoi = selectedRecords.filter(r => !normalizeDoi(r.paper.doi)).length
  const locked = loading || !!busy
  const filtersLocked = locked || !!editor || !!confirmDelete

  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!editor || active.current) return
    active.current = true; setBusy('Saving changes…'); setError('')
    try {
      const tags = [...new Set(editor.tags.split(',').map(t => t.trim()).filter(Boolean))]
      // The API uses Save Paper for both creation and metadata updates.
      // Send the original paper unchanged; do not rewrite publication metadata.
      await api.post(endpoint, { paper: editor.record.paper, notes: editor.notes.trim(), tags })
      setEditor(null)
      toast.success('Reference updated')
      await load(appliedQuery, tag)
    } catch (e) { setError(errorMessage(e)) }
    finally { active.current = false; setBusy('') }
  }

  async function remove() {
    if (!confirmDelete || active.current) return
    active.current = true; setBusy('Removing reference…'); setError('')
    try {
      await api.delete(endpoint + '/' + encodeURIComponent(confirmDelete.reference_id))
      setConfirmDelete(null)
      toast.success('Reference removed')
      await load(appliedQuery, tag)
    } catch (e) { setError(errorMessage(e)) }
    finally { active.current = false; setBusy('') }
  }

  async function exportBibtex() {
    if (active.current || !selectedDois.length || missingDoi) return
    active.current = true; setBusy('Verifying selected references and preparing BibTeX…'); setError('')
    try {
      const { data } = await api.post('/export/bibtex', { dois: selectedDois }, { responseType: 'blob' })
      const objectUrl = URL.createObjectURL(data)
      const anchor = document.createElement('a')
      anchor.href = objectUrl; anchor.download = 'references.bib'
      document.body.appendChild(anchor); anchor.click(); anchor.remove()
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000)
      toast.success('Bibliography downloaded')
    } catch (e) {
      const response = (e as {response?: {data?: unknown}}).response?.data
      if (response instanceof Blob) {
        try {
          const body = JSON.parse(await response.text()) as { detail?: unknown }
          setError(typeof body.detail === 'string' ? body.detail : 'Bibliography export failed. Check citation verification.')
        } catch { setError(errorMessage(e)) }
      } else setError(errorMessage(e))
    } finally { active.current = false; setBusy('') }
  }

  return <div className="rl-page">
    <style>{`
      .rl-page{display:grid;grid-template-columns:minmax(0,1fr);gap:24px;min-width:0;max-width:100%;overflow-wrap:anywhere}
      .rl-page *{box-sizing:border-box}
      .rl-page .agentic-panel,.rl-page .rl-card,.rl-page .rl-grid>*{min-width:0;max-width:100%}
      .rl-page .rl-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
      .rl-page .rl-spread{justify-content:space-between}
      .rl-page .rl-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:14px}
      .rl-page .rl-input{width:100%;padding:12px;border:1px solid #42627a;border-radius:9px;min-height:44px;background:transparent;color:inherit;font:inherit}
      .rl-page .rl-input:focus{outline:2px solid #00b7d8;outline-offset:2px}
      .rl-page select option{background:Canvas;color:CanvasText}
      .rl-page label.rl-field{display:grid;gap:8px;font-weight:600;font-size:13px;min-width:0}
      .rl-page textarea{resize:vertical;min-height:100px}
      .rl-page .rl-card{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;border:1px solid #42627a;border-radius:12px;padding:18px;margin:14px 0}
      .rl-page .rl-card h3,.rl-page .rl-card p{margin:0}
      .rl-page .rl-card h3{font-size:18px;line-height:1.5}
      .rl-page .rl-card p{line-height:1.65}
      .rl-page .rl-chip{border:1px solid #42627a;background:#00b7d80d;border-radius:999px;padding:5px 10px;font-size:12px}
      .rl-page .rl-notes{white-space:pre-wrap;overflow-wrap:anywhere;background:#00b7d807;border-radius:8px;padding:12px;border:1px solid #42627a}
      .rl-page .rl-stat{border:1px solid #42627a;border-radius:10px;display:grid;gap:8px;padding:14px}
      .rl-page .rl-stat strong{font-size:26px;color:#00b7d8}
      .rl-page .rl-action{border:1px solid #42627a;border-radius:8px;color:inherit;background:transparent;padding:9px 12px;display:inline-flex;align-items:center;gap:7px;text-decoration:none;font-size:13px;cursor:pointer}
      .rl-page .rl-action:hover{border-color:#00b7d8}
      .rl-page .rl-action:disabled,.rl-page button:disabled{opacity:.5;cursor:not-allowed}
      .rl-page input[type=checkbox]{accent-color:#00b7d8}
      .rl-page .rl-edit{border:1px solid #42627a;border-radius:10px;padding:16px;display:grid;gap:15px;margin-top:8px}
      .rl-page .rl-warning{border:1px solid #f59e0b85;border-radius:10px;padding:14px;display:grid;gap:12px}
      @media(prefers-reduced-motion:reduce){.rl-page .spinning{animation:none}}
    `}</style>
    <header className="module-heading">
      <div className="eyebrow discovery-eyebrow"><BookOpen size={16}/> PERSONAL RESEARCH WORKSPACE</div>
      <h1>Research Library</h1>
      <p>Organize saved publications, manage research notes and build verified bibliographies.</p>
    </header>
    <section className="agentic-panel">
      <div className="rl-row rl-spread"><h2>Your saved papers</h2><button className="secondary-button" disabled={filtersLocked} onClick={() => void load(appliedQuery, tag)}><RefreshCw size={16}/> Refresh</button></div>
      <p className="muted">Save papers from Paper Discovery. Saved records are not automatically verified. Citation counts are database-reported snapshots and may differ across sources.</p>
      <div className="rl-grid" style={{margin:'18px 0'}}>
        <div className="rl-stat"><small>Matching references</small><strong>{total}</strong></div>
        <div className="rl-stat"><small>Selected references</small><strong>{selectedRecords.length}</strong></div>
        <div className="rl-stat"><small>Known tags</small><strong>{knownTags.length}</strong></div>
      </div>
      <form onSubmit={search}>
        <div className="rl-grid">
          <label className="rl-field">Search library<input className="rl-input" maxLength={500} value={query} onChange={e => setQuery(e.target.value)} placeholder="Title, author, DOI or keyword" disabled={filtersLocked}/></label>
          <label className="rl-field">Filter by tag<select className="rl-input" value={tag} onChange={e => setTag(e.target.value)} disabled={filtersLocked}><option value="">All tags</option>{knownTags.map(t => <option key={t} value={t}>{t}</option>)}</select></label>
        </div>
        <div className="rl-row" style={{marginTop:14}}>
          <label className="rl-row">Sort by <select className="rl-input" style={{width:"auto"}} value={sort} onChange={e => setSort(e.target.value as "saved" | "most_cited")} disabled={filtersLocked}><option value="saved">Saved order</option><option value="most_cited">Most cited</option></select></label>
          <button className="primary-button" disabled={filtersLocked}><Search size={16}/> Search</button>
          <button className="secondary-button" type="button" disabled={filtersLocked} onClick={() => {setQuery('');setAppliedQuery('');setTag('');void load()}}>Clear filters</button>
          <Link className="secondary-button" to="/research">Discover papers <ExternalLink size={15}/></Link>
        </div>
      </form>
    </section>
    {error && <div className="warning-message" role="alert">{error}</div>}
    {(loading || busy) && <div className="agentic-panel rl-row" role="status"><LoaderCircle size={18} className="spinning"/>{busy || 'Loading library…'}</div>}
    {!loading && <section className="agentic-panel">
      <div className="rl-row rl-spread"><h2>References</h2><div className="rl-row">
        <label className="rl-row"><input type="checkbox" checked={records.length>0 && selectedRecords.length===records.length} disabled={locked || !records.length} onChange={e => setSelected(e.target.checked ? records.map(r=>r.reference_id) : [])}/> Select all shown</label>
        <button className="primary-button" disabled={locked || !selectedDois.length || missingDoi>0} onClick={exportBibtex}><Download size={16}/> Export BibTeX ({selectedRecords.length})</button>
      </div></div>
      {missingDoi>0 && <p className="warning-message">Some selected references have no DOI. Deselect those records to export through the verified citation service.</p>}
      {!records.length && <div className="discovery-empty"><Bookmark size={35}/><h3>{appliedQuery || tag ? 'No matching references' : 'Your library is empty'}</h3><p>{appliedQuery || tag ? 'Try a different search or clear the filters.' : 'Discover papers and save them to your research workspace.'}</p><Link className="primary-button" to="/research">Discover papers</Link></div>}
      {displayRecords.map(record => {
        const p = record.paper
        const doi = normalizeDoi(p.doi)
        const original = paperUrl(p)
        const editing = editor?.record.reference_id===record.reference_id
        return <article className="rl-card" key={record.reference_id}>
          <div className="rl-row rl-spread">
            <div className="rl-row"><label className="rl-row"><input type="checkbox" checked={selected.includes(record.reference_id)} disabled={locked} onChange={e => setSelected(prev => e.target.checked ? [...new Set([...prev,record.reference_id])] : prev.filter(id=>id!==record.reference_id))}/> Select</label><span className="neutral-badge"><Bookmark size={13}/> Saved</span>{p.source && <span className="neutral-badge">{p.source}</span>}</div>
            <small className="muted">Saved: {dateLabel(record.saved_at)}</small>
          </div>
          <h3>{p.title}</h3>
          <p className="muted">{p.authors?.join(', ') || 'Authors unavailable'}</p>
          <div className="rl-row"><span>{p.year ?? 'Year unavailable'}</span><span className="rl-chip" title="Database-reported citation count; not a quality or authenticity score">{typeof p.citation_count === 'number' && Number.isFinite(p.citation_count) && p.citation_count >= 0 ? 'Cited by ' + p.citation_count.toLocaleString() + ' · ' + (p.citation_count_source?.trim() || 'Source not recorded') : 'Citations: Not available'}</span>{p.journal && <span className="muted">· {p.journal}</span>}{doi ? <span className="rl-chip">DOI: {doi}</span> : <span className="neutral-badge">DOI unavailable</span>}</div>
          {!!record.tags?.length && <div className="rl-row">{record.tags.map(t=><span key={t} className="rl-chip">{t}</span>)}</div>}
          {record.notes && <div className="rl-notes"><strong>Research notes</strong><p>{record.notes}</p></div>}
          {p.abstract && <details className="technical-details"><summary>Read abstract</summary><p>{p.abstract}</p></details>}
          <div className="rl-row">
            {original && <a className="rl-action" href={original} target="_blank" rel="noopener noreferrer"><ExternalLink size={15}/> Original paper</a>}
            {doi && <Link className="rl-action" to={'/citations?doi='+encodeURIComponent(doi)}><ShieldCheck size={15}/> Verify citation</Link>}
            <button className="rl-action" disabled={locked || !!editor || !!confirmDelete} onClick={()=>setEditor({record,notes:record.notes??'',tags:(record.tags??[]).join(', ')})}><Pencil size={15}/> Edit notes & tags</button>
            <button className="rl-action" disabled={locked || !!editor || !!confirmDelete} onClick={()=>setConfirmDelete(record)}><Trash2 size={15}/> Remove</button>
          </div>
          {editing && editor && <form className="rl-edit" onSubmit={save}>
            <h3>Edit research notes</h3>
            <label className="rl-field">Notes<textarea className="rl-input" value={editor.notes} onChange={e=>setEditor({...editor,notes:e.target.value})} disabled={!!busy}/></label>
            <label className="rl-field">Tags (comma separated)<input className="rl-input" value={editor.tags} onChange={e=>setEditor({...editor,tags:e.target.value})} disabled={!!busy}/></label>
            <div className="rl-row"><button className="primary-button" disabled={locked}><Check size={16}/> Save changes</button><button type="button" className="secondary-button" disabled={!!busy} onClick={()=>setEditor(null)}><X size={16}/> Cancel</button></div>
          </form>}
          {confirmDelete?.reference_id===record.reference_id && <div className="rl-warning" role="alert"><strong>Remove this reference from your library?</strong><p>This removes your saved reference and its notes. It does not delete the original publication.</p><div className="rl-row"><button className="reject-button" disabled={locked} onClick={remove}><Trash2 size={15}/> Confirm removal</button><button className="secondary-button" disabled={!!busy} onClick={()=>setConfirmDelete(null)}>Cancel</button></div></div>}
        </article>
      })}
    </section>}
  </div>
}
