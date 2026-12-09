import { useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Network, Search, LoaderCircle, ExternalLink, ShieldCheck, Maximize, Minimize, ArrowRight, AlertTriangle } from 'lucide-react'
import { ReactFlow, Background, Controls, MarkerType, Position } from '@xyflow/react'
import type { Node, Edge } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import api from '../services/api'

type PaperNode = {
  id: string
  title: string
  doi: string | null
  year: number | null
  citation_count: number | null
  is_retracted: boolean | null
  role: string
  source: string
}
type NetworkResult = {
  status: string
  central_paper_id: string
  doi: string
  nodes: PaperNode[]
  edges: { source: string; target: string; relationship: string }[]
  total_nodes: number
  total_edges: number
  errors: string[]
}

const roles: Record<string, string> = { central: 'Central paper', reference: 'Cited reference', citing: 'Citing publication' }
const colors: Record<string, string> = { central: '#00D9FF', reference: '#F59E0B', citing: '#10B981' }
const normalizeDoi = (value: string) => value.trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, '').replace(/^doi:\s*/i, '').trim()
const countText = (n: number | null) => typeof n === 'number' && Number.isFinite(n) && n >= 0 ? n.toLocaleString() : 'Not available'
const shortTitle = (title: string) => title.length > 76 ? title.slice(0, 73) + '…' : title
function safeUrl(value: string) {
  try {
    const u = new URL(value)
    return ['http:', 'https:'].includes(u.protocol) ? u.href : undefined
  } catch { return undefined }
}
function getError(error: unknown) {
  const e = error as { response?: { data?: { detail?: unknown } }; message?: string }
  const detail = e.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(x => String(x.msg ?? 'Invalid input')).join('; ')
  return e.message || 'Unable to retrieve the citation network.'
}

export default function CitationNetwork() {
  const [params] = useSearchParams()
  const [doi, setDoi] = useState(params.get('doi') ?? '')
  const [limit, setLimit] = useState(5)
  const [result, setResult] = useState<NetworkResult | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [expanded, setExpanded] = useState(false)
  const active = useRef(false)

  const nodes = result?.nodes ?? []
  const central = nodes.find(n => n.id === result?.central_paper_id)
  const selected = nodes.find(n => n.id === selectedId) ?? central
  const differences = !!result && normalizeDoi(doi).toLowerCase() !== result.doi.toLowerCase()

  const graph = useMemo(() => {
    if (!result) return { nodes: [] as Node[], edges: [] as Edge[] }
    // Deterministic layout: citing publications -> central paper -> references.
    // Do not fabricate any citation relationship. Only backend edges appear.
    const left = result.nodes.filter(n => n.role === 'citing' && n.id !== result.central_paper_id)
    const right = result.nodes.filter(n => n.role !== 'citing' && n.id !== result.central_paper_id)
    const maxRows = Math.max(left.length, right.length, 1)
    const centerY = (maxRows - 1) * 112 / 2
    const positionFor = (n: PaperNode) => {
      if (n.id === result.central_paper_id) return { x: 0, y: centerY }
      const group = n.role === 'citing' ? left : right
      return { x: n.role === 'citing' ? -440 : 440, y: group.indexOf(n) * 112 + (maxRows - group.length) * 56 }
    }
    const flowNodes: Node[] = result.nodes.map(n => ({
      id: n.id,
      position: positionFor(n),
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
      data: { label: <div style={{ textAlign: 'left', lineHeight: 1.4 }}>
        <div style={{ fontSize: 10, fontWeight: 700, color: n.is_retracted === true ? '#F87171' : colors[n.role] || '#94A3B8' }}>{n.is_retracted === true ? 'RETRACTED · ' : ''}{roles[n.role] ?? n.role}</div>
        <div style={{ fontSize: 12, fontWeight: 600, margin: '5px 0' }}>{shortTitle(n.title)}</div>
        <div style={{ fontSize: 11, color: '#B8CDE0' }}>{n.year ?? 'Year unknown'} · Cited by {countText(n.citation_count)}</div>
      </div> },
      style: {
        background: '#132F4C',
        color: '#E2E8F0',
        width: 250,
        border: (n.id === selectedId ? '3px' : '1px') + ' solid ' + (n.is_retracted === true ? '#F87171' : colors[n.role] || '#94A3B8'),
        borderRadius: 12, padding: 12,
      },
      draggable: false,
      selectable: true,
    }))
    const ids = new Set(flowNodes.map(n => n.id))
    const flowEdges: Edge[] = result.edges.filter(e => ids.has(e.source) && ids.has(e.target)).map((e, i) => ({
      id: 'edge-' + i,
      source: e.source,
      target: e.target,
      type: 'default',
      animated: false,
      style: { stroke: e.source === result.central_paper_id ? '#F59E0B' : '#10B981', strokeWidth: 2, opacity: .95 },
      markerEnd: { type: MarkerType.ArrowClosed, color: e.source === result.central_paper_id ? '#F59E0B' : '#10B981' },
    }))
    return { nodes: flowNodes, edges: flowEdges }
  }, [result, selectedId])

  async function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (active.current) return
    const normalized = normalizeDoi(doi)
    if (!/^10\.\d{4,9}\/\S+$/.test(normalized)) {
      setError('Enter a valid DOI or DOI URL.')
      return
    }
    active.current = true
    setLoading(true); setError(''); setResult(null); setSelectedId(''); setDoi(normalized)
    try {
      const { data } = await api.post<NetworkResult>('/analytics/citation-network', { doi: normalized, limit })
      if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) throw new Error('Unexpected citation network response.')
      if (data.nodes.length && !data.nodes.some(n => n.id === data.central_paper_id)) throw new Error('Citation network did not contain its central publication.')
      setResult(data)
      setSelectedId(data.central_paper_id)
    } catch (e) { setError(getError(e)) }
    finally { active.current = false; setLoading(false) }
  }

  function toggleExpanded() {
    setExpanded(v => !v)
  }

  return <div className="cn-page">
    <style>{`
      .cn-page{display:grid;grid-template-columns:minmax(0,1fr);gap:24px;min-width:0;max-width:100%;overflow-wrap:anywhere}
      .cn-page *{box-sizing:border-box}
      .cn-page .agentic-panel,.cn-page .cn-graph-wrap{min-width:0;max-width:100%}
      .cn-page .cn-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
      .cn-page .cn-spread{justify-content:space-between}
      .cn-page .cn-form{display:grid;grid-template-columns:minmax(0,1fr) minmax(130px,180px) auto;align-items:end;gap:14px;margin-top:18px}
      .cn-page .cn-field{display:grid;gap:8px;min-width:0;font-size:13px;font-weight:600}
      .cn-page .cn-input{min-height:46px;width:100%;min-width:0;box-sizing:border-box;border:1px solid #42627a;border-radius:9px;background:transparent;color:inherit;padding:12px;font:inherit}
      .cn-page .cn-input:focus{outline:2px solid #00b7d8;outline-offset:2px}
      .cn-page select option{background:Canvas;color:CanvasText}
      .cn-page .cn-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:12px;margin:18px 0}
      .cn-page .cn-stat{border:1px solid #42627a;border-radius:10px;padding:14px;display:grid;gap:8px}
      .cn-page .cn-stat strong{font-size:24px;color:#00b7d8}
      .cn-page .cn-legend{display:flex;flex-wrap:wrap;gap:16px;margin:15px 0;font-size:13px}
      .cn-page .cn-dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
      .cn-page .cn-graph-wrap{height:590px;border:1px solid #42627a;border-radius:12px;overflow:hidden;background:#0A1929}
      .cn-page .cn-graph-wrap .react-flow{background:#0A1929;--xy-background-color:#0A1929;--xy-background-color-default:#0A1929}
      .cn-page .cn-graph-wrap .react-flow__background{background-color:#0A1929}
      .cn-page .cn-graph-wrap .react-flow__controls-button{background:#132F4C;color:#E2E8F0;border-color:#1E3A5F}
      .cn-page .cn-graph-wrap .react-flow__controls-button svg{fill:currentColor}
      .cn-page .cn-graph-wrap .react-flow__node{cursor:pointer}
      .cn-page .cn-graph-wrap .react-flow__attribution{background:#132F4C;color:#E2E8F0}
      .cn-page .cn-graph-wrap .react-flow__attribution a{color:#B8CDE0}
      .cn-page .cn-expanded{position:fixed;inset:12px;z-index:1000;background:#0A1929;border:1px solid #42627a;border-radius:12px;padding:12px;display:grid;grid-template-rows:auto minmax(0,1fr);gap:12px;color:#E2E8F0}
      .cn-page .cn-expanded .cn-graph-wrap{height:100%;min-height:0}
      .cn-page .cn-detail{border:1px solid #42627a;border-radius:12px;padding:16px;margin-top:16px;min-width:0}
      .cn-page .cn-list{display:grid;gap:8px;margin-top:12px}
      .cn-page .cn-list-item{width:100%;text-align:left;border:1px solid #42627a;border-radius:9px;padding:12px;background:transparent;color:inherit;cursor:pointer;overflow-wrap:anywhere}
      .cn-page .cn-list-item[aria-pressed=true]{border-color:#00b7d8;background:#00b7d811}
      .cn-page .cn-list-item small{display:block;margin-top:5px;opacity:.78}
      .cn-page .cn-links{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
      .cn-page a:not(.secondary-button){color:#00b7d8}
      .cn-page button:disabled{opacity:.5;cursor:not-allowed}
      @media(max-width:750px){.cn-page .cn-form{grid-template-columns:minmax(0,1fr)}.cn-page .cn-graph-wrap{height:480px}}
      @media(prefers-reduced-motion:reduce){.cn-page .spinning{animation:none}}
    `}</style>
    <header className="module-heading">
      <div className="eyebrow discovery-eyebrow"><Network size={16}/> CITATION INTELLIGENCE</div>
      <h1>Citation Network</h1>
      <p>Explore real citation relationships between academic publications using OpenAlex.</p>
    </header>
    <section className="agentic-panel">
      <h2>Explore a publication</h2>
      <p className="muted">Enter a DOI to retrieve a bounded selection of references and citing publications.</p>
      <form className="cn-form" onSubmit={search}>
        <label className="cn-field">DOI or DOI URL<input className="cn-input" value={doi} onChange={e=>setDoi(e.target.value)} placeholder="10.1038/nature14539" required disabled={loading}/></label>
        <label className="cn-field">Papers per direction<select className="cn-input" value={limit} onChange={e=>setLimit(Number(e.target.value))} disabled={loading}>
          {[3,5,10].map(n=><option value={n} key={n}>{n} papers</option>)}
        </select></label>
        <button className="primary-button" disabled={loading}><Search size={17}/> Explore network</button>
      </form>
    </section>
    {error && <div className="warning-message" role="alert">{error}</div>}
    {loading && <div className="agentic-panel cn-row" role="status"><LoaderCircle size={20} className="spinning"/> Retrieving citation relationships from OpenAlex…</div>}
    {result && <>
      {!!result.errors?.length && <div className="warning-message"><strong><AlertTriangle size={15}/> Source warnings</strong><ul>{[...new Set(result.errors)].map(e=><li key={e}>{e}</li>)}</ul></div>}
      {differences && <div className="warning-message">The network below belongs to the previously submitted DOI.</div>}
      <section className="agentic-panel">
        <div className="cn-row cn-spread"><h2>{central?.title || 'Citation network'}</h2><span className={'status-badge ' + (result.status === 'success' ? 'success' : 'warning')}>{result.status.replaceAll('_',' ')}</span></div>
        <p className="muted">OpenAlex-reported citation data. The displayed network is a sample, not every citation.</p>
        <div className="cn-stats">
          {[['Displayed publications',result.total_nodes],['Citation relationships',result.total_edges],['References shown',nodes.filter(n=>n.role==='reference').length],['Citing papers shown',nodes.filter(n=>n.role==='citing').length]].map(([label,value])=><div className="cn-stat" key={label}><small>{label}</small><strong>{value}</strong></div>)}
        </div>
        {nodes.length > 0 ? <>
          <div className="cn-legend">
            {Object.entries(roles).map(([key,label])=><span key={key}><span className="cn-dot" style={{background:colors[key]}}/>{label}</span>)}
            <span><span className="cn-dot" style={{background:'#F87171'}}/>Reported retracted</span>
            <span className="cn-row"><ArrowRight size={15}/> Arrow points to the cited paper</span>
          </div>
          <div className={expanded ? 'cn-expanded' : ''}>
            <div className="cn-row cn-spread" style={{marginBottom:expanded?0:12}}>
              <span className="muted">Click a node to inspect it. Use zoom and pan to explore.</span>
              <button className="secondary-button" onClick={toggleExpanded}>{expanded?<Minimize size={16}/>:<Maximize size={16}/>} {expanded?'Close expanded view':'Expand graph'}</button>
            </div>
            <div className="cn-graph-wrap">
              <ReactFlow nodes={graph.nodes} edges={graph.edges} onNodeClick={(_,node)=>setSelectedId(node.id)}
                fitView fitViewOptions={{padding:.17}} minZoom={.15} maxZoom={2.5} nodesDraggable={false}
                nodesConnectable={false} panOnDrag zoomOnScroll={false} zoomOnPinch
                preventScrolling={false}>
                <Background color="#29475C" gap={24} size={1}/>
                <Controls showInteractive={false}/>
              </ReactFlow>
            </div>
          </div>
          {selected && <article className="cn-detail" aria-live="polite">
            <div className="cn-row"><span className="neutral-badge">{roles[selected.role] ?? selected.role}</span>
              {selected.is_retracted === true ? <span className="status-badge danger">Reported retracted</span> : selected.is_retracted === false ? <span className="neutral-badge">Not marked retracted by OpenAlex</span> : <span className="status-badge warning">Retraction status unknown</span>}
            </div>
            <h3>{selected.title}</h3>
            <p className="muted">{selected.year ?? 'Year unavailable'} · {selected.source} · Cited by {countText(selected.citation_count)}</p>
            <p>DOI: {selected.doi ?? 'Not available'}</p>
            <div className="cn-links">
              {selected.doi && <a className="secondary-button" href={'https://doi.org/'+encodeURI(selected.doi)} target="_blank" rel="noopener noreferrer"><ExternalLink size={15}/> Original publication</a>}
              {safeUrl(selected.id) && <a className="secondary-button" href={safeUrl(selected.id)} target="_blank" rel="noopener noreferrer"><ExternalLink size={15}/> OpenAlex record</a>}
              {selected.doi && <Link className="secondary-button" to={'/citations?doi='+encodeURIComponent(selected.doi)}><ShieldCheck size={15}/> Verify citation</Link>}
              {selected.doi && selected.id !== central?.id && <button className="secondary-button" onClick={()=>setDoi(selected.doi ?? '')}>Use DOI for next search</button>}
            </div>
            <p className="muted">Citation links and counts do not prove scientific validity. Use Citation Verifier for metadata and integrity checks.</p>
          </article>}
          <details className="technical-details" style={{marginTop:18}}>
            <summary>Browse all displayed publications ({nodes.length})</summary>
            <div className="cn-list">
              {nodes.map(n=><button type="button" className="cn-list-item" key={n.id} aria-pressed={selected?.id===n.id} onClick={()=>setSelectedId(n.id)}>
                <strong>{n.title}</strong><small>{roles[n.role] ?? n.role} · {n.year ?? 'Unknown year'} · Cited by {countText(n.citation_count)}{n.is_retracted===true?' · Retracted':''}</small>
              </button>)}
            </div>
          </details>
        </> : <div className="discovery-empty"><Network size={32}/><p>No network records returned. Check the DOI and source warnings.</p></div>}
      </section>
    </>}
    {!result&&!loading&&!error&&<div className="discovery-empty"><Network size={40}/><h2>Discover connections between papers</h2><p>Enter a publication DOI to start exploring its citation network.</p></div>}
  </div>
}
