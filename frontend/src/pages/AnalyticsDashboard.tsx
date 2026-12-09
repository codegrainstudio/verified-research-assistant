import { useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Activity, RefreshCw, LoaderCircle, Database, Clock, CheckCircle2, AlertTriangle, Cpu, Wallet, Search } from 'lucide-react'
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell } from 'recharts'
import api from '../services/api'

type RequestRecord = { method: string; endpoint: string; status_code: number; duration_seconds: number; timestamp: string }
type Performance = {
  api: {
    total_requests: number
    successful_requests: number
    failed_requests: number
    success_rate: number
    average_response_time: number
    maximum_response_time: number
    history_size: number
    recent_requests: RequestRecord[]
  }
  integrity_cache: {
    cached_publications: number
    cache_hits: number
    cache_misses: number
    hit_rate: number
    ttl_seconds: number
    maximum_cache_size: number
  }
}
type WorkflowMetrics = {
  thread_id?: string
  status?: string
  current_agent?: string
  execution_logs?: string[]
  errors?: string[]
  retry_count?: number
  papers_retrieved?: number
  evidence_retrieved?: number
  input_tokens?: number
  output_tokens?: number
  total_tokens?: number
  embedding_tokens?: number
  estimated_cost?: number
}

const numberText = (v?: number | null) => typeof v === 'number' && Number.isFinite(v) ? v.toLocaleString() : 'Not available'
const percentText = (v?: number | null) => typeof v === 'number' && Number.isFinite(v) ? v.toFixed(1) + '%' : 'Not available'
const secondsText = (v?: number | null) => typeof v === 'number' && Number.isFinite(v) ? v.toFixed(3) + ' s' : 'Not available'
const statusText = (v?: string) => (v ?? 'Not available').replaceAll('_',' ')
function dateText(v: string) {
  const date = new Date(v)
  return Number.isNaN(date.getTime()) ? v : date.toLocaleString()
}
function shortEndpoint(endpoint: string) { return endpoint.replace(/^\/api\/v1\//,'/') }
function errorMessage(error: unknown) {
  const e = error as {response?: {data?: {detail?: unknown}};message?:string}
  const detail = e.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(x=>String(x.msg ?? 'Invalid input')).join('; ')
  return e.message || 'Request failed.'
}

function Stat({ label, value, hint, icon }: {label:string;value:string;hint?:string;icon?:ReactNode}) {
  return <div className="ad-stat">
    <div className="ad-row ad-spread"><span className="muted">{label}</span>{icon&&<span className="ad-icon">{icon}</span>}</div>
    <strong>{value}</strong>
    {hint&&<small className="muted">{hint}</small>}
  </div>
}

export default function AnalyticsDashboard() {
  const [data,setData] = useState<Performance|null>(null)
  const [loading,setLoading] = useState(true)
  const [error,setError] = useState('')
  const [updatedAt,setUpdatedAt] = useState('')
  const [hideBackground,setHideBackground] = useState(true)
  const [thread,setThread] = useState('')
  const [workflow,setWorkflow] = useState<WorkflowMetrics|null>(null)
  const [workflowThread,setWorkflowThread] = useState('')
  const [workflowBusy,setWorkflowBusy] = useState(false)
  const [workflowError,setWorkflowError] = useState('')
  const perfRequest = useRef(0)
  const workflowRequest = useRef(0)

  async function refresh() {
    const id = ++perfRequest.current
    setLoading(true);setError('')
    try {
      const {data:response} = await api.get<Performance>('/analytics/performance')
      if (!response.api || !response.integrity_cache || !Array.isArray(response.api.recent_requests)) throw new Error('Unexpected analytics response.')
      if (id !== perfRequest.current) return
      setData(response);setUpdatedAt(new Date().toISOString())
    } catch(e) { if(id===perfRequest.current) setError(errorMessage(e)) }
    finally { if(id===perfRequest.current) setLoading(false) }
  }

  useEffect(()=>{
    void refresh()
    return ()=>{perfRequest.current+=1;workflowRequest.current+=1}
  },[])

  async function lookupWorkflow(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const id = thread.trim()
    if (!id || workflowBusy) return
    const request = ++workflowRequest.current
    setWorkflowBusy(true);setWorkflowError('');setWorkflow(null)
    try {
      const {data:response} = await api.get<WorkflowMetrics>('/analytics/workflow/'+encodeURIComponent(id))
      if (request!==workflowRequest.current) return
      setWorkflow(response);setWorkflowThread(id)
    } catch(e) { if(request===workflowRequest.current) setWorkflowError(errorMessage(e)) }
    finally { if(request===workflowRequest.current) setWorkflowBusy(false) }
  }

  const recent = useMemo(()=>{
    const requests = data?.api.recent_requests ?? []
    return requests.filter(r=>!hideBackground || (r.endpoint!=='/api/v1/health' && r.endpoint!=='/api/v1/analytics/performance' && r.method!=='OPTIONS'))
  },[data,hideBackground])

  const latencyChart = useMemo(()=>[...recent].reverse().map((r,i)=>({
    id:i+1,
    endpoint:r.method+' '+shortEndpoint(r.endpoint),
    latency:Math.round(r.duration_seconds*100000)/100,
    status:r.status_code,
  })),[recent])

  const cache = data?.integrity_cache
  const stats = data?.api
  const successfulShare = stats && stats.total_requests>0 ? Math.max(0,Math.min(100,100*stats.successful_requests/stats.total_requests)) : 0
  const cacheTotal = cache ? cache.cache_hits+cache.cache_misses : 0
  const cacheShare = cache && cacheTotal>0 ? Math.max(0,Math.min(100,100*cache.cache_hits/cacheTotal)) : 0

  return <div className="ad-page">
    <style>{`
      .ad-page{display:grid;grid-template-columns:minmax(0,1fr);gap:24px;min-width:0;max-width:100%;overflow-wrap:anywhere}
      .ad-page *{box-sizing:border-box}
      .ad-page .agentic-panel,.ad-page .ad-stat,.ad-page .ad-chart{min-width:0;max-width:100%}
      .ad-page .ad-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
      .ad-page .ad-spread{justify-content:space-between}
      .ad-page .ad-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,185px),1fr));gap:12px;margin:18px 0}
      .ad-page .ad-stat{display:grid;align-content:start;gap:10px;padding:16px;border:1px solid #42627a;border-radius:12px;min-height:110px}
      .ad-page .ad-stat strong{font-size:clamp(20px,2vw,27px);color:#00b7d8;line-height:1.2}
      .ad-page .ad-icon{color:#00b7d8;display:flex;align-items:center}
      .ad-page .ad-chart{height:290px;width:100%;margin-top:18px;border:1px solid #42627a;border-radius:12px;padding:12px;background:#0A1929;color:#E2E8F0}
      .ad-page .ad-track{background:#64748b33;border-radius:999px;height:12px;display:flex;overflow:hidden;margin:14px 0 12px}
      .ad-page .ad-track>span{height:100%}
      .ad-page .ad-list{display:grid;gap:8px;margin-top:12px}
      .ad-page .ad-request{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:10px;align-items:center;border:1px solid #42627a;border-radius:9px;padding:12px}
      .ad-page .ad-request small{display:block;margin-top:4px;opacity:.75}
      .ad-page .ad-input{min-height:46px;width:100%;min-width:0;border:1px solid #42627a;border-radius:9px;background:transparent;color:inherit;padding:12px;font:inherit}
      .ad-page .ad-input:focus{outline:2px solid #00b7d8;outline-offset:2px}
      .ad-page .ad-form{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:end;margin:16px 0}
      .ad-page .ad-field{display:grid;gap:8px;min-width:0;font-size:13px;font-weight:600}
      .ad-page .ad-log{padding:10px 12px;border-left:2px solid #00b7d8;background:#00b7d809;border-radius:4px;line-height:1.6;white-space:pre-wrap}
      .ad-page .ad-tip{padding:12px 14px;border:1px solid #42627a;border-radius:9px;line-height:1.6}
      .ad-page button:disabled{opacity:.55;cursor:not-allowed}
      .ad-page input[type=checkbox]{accent-color:#00b7d8}
      @media(max-width:650px){.ad-page .ad-form{grid-template-columns:minmax(0,1fr)}.ad-page .ad-request{grid-template-columns:minmax(0,1fr) auto}.ad-page .ad-request .ad-duration{grid-column:1/-1}.ad-page .ad-chart{height:240px;padding:4px}}
      @media(prefers-reduced-motion:reduce){.ad-page .spinning{animation:none}}
    `}</style>
    <header className="module-heading">
      <div className="eyebrow discovery-eyebrow"><Activity size={16}/> SYSTEM OBSERVABILITY</div>
      <h1>Analytics Dashboard</h1>
      <p>Monitor real API performance, publication integrity caching and research workflow costs.</p>
    </header>
    <section className="agentic-panel">
      <div className="ad-row ad-spread">
        <div><h2>API performance</h2><p className="muted">{updatedAt?'Last refreshed: '+dateText(updatedAt):'Backend performance snapshot'}</p></div>
        <button className="secondary-button" disabled={loading} onClick={()=>void refresh()}><RefreshCw size={16} className={loading?'spinning':''}/> Refresh</button>
      </div>
      {error && <div className="warning-message" role="alert">{error}{data?' Displaying the last successful snapshot.':''}</div>}
      {loading && <div className="ad-row" role="status"><LoaderCircle size={17} className="spinning"/> Loading performance metrics…</div>}
      {stats && <>
        <div className="ad-grid">
          <Stat label="Total requests" value={numberText(stats.total_requests)} icon={<Activity size={18}/>} />
          <Stat label="HTTP success rate" value={stats.total_requests>0?percentText(stats.success_rate):'Not available'} icon={<CheckCircle2 size={18}/>} />
          <Stat label="Average response" value={secondsText(stats.average_response_time)} icon={<Clock size={18}/>} />
          <Stat label="Maximum response" value={secondsText(stats.maximum_response_time)} icon={<Clock size={18}/>} />
        </div>
        <div className="ad-row ad-spread"><strong>HTTP request outcomes</strong><small className="muted">Backend-reported totals</small></div>
        <div className="ad-track" aria-label="Successful and failed HTTP requests">
          <span style={{width:successfulShare+'%',background:'#10B981'}}/>
          {stats.total_requests>0&&<span style={{width:(100-successfulShare)+'%',background:'#F87171'}}/>}
        </div>
        <div className="ad-row ad-spread"><span>Successful: <strong>{numberText(stats.successful_requests)}</strong></span><span>Failed: <strong>{numberText(stats.failed_requests)}</strong></span></div>
        <p className="ad-tip muted" style={{marginTop:16}}>These totals include health checks, monitoring and other HTTP requests. A successful HTTP response does not mean all academic databases succeeded or that every research claim was verified.</p>
      </>}
    </section>
    {stats && <section className="agentic-panel">
      <div className="ad-row ad-spread"><h2>Recent request latency</h2><label className="ad-row"><input type="checkbox" checked={hideBackground} onChange={e=>setHideBackground(e.target.checked)}/> Hide health, monitor &amp; preflight requests</label></div>
      <p className="muted">Based on the recent requests returned by the backend only. Each bar is one HTTP request, in milliseconds.</p>
      {latencyChart.length>0 ? <div className="ad-chart">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={latencyChart} margin={{top:12,right:10,left:5,bottom:15}}>
            <CartesianGrid stroke="#29475C" strokeDasharray="3 3" vertical={false}/>
            <XAxis dataKey="id" stroke="#B8CDE0" tick={{fontSize:11}} label={{value:'Requests (oldest → newest)',position:'insideBottom',offset:-10,fill:'#B8CDE0',fontSize:11}}/>
            <YAxis stroke="#B8CDE0" tick={{fontSize:11}} width={62} tickFormatter={v=>v.toLocaleString()+' ms'}/>
            <Tooltip contentStyle={{background:'#132F4C',border:'1px solid #42627a',borderRadius:8,color:'#E2E8F0'}} itemStyle={{color:'#E2E8F0'}}
              labelFormatter={(_,payload)=>String(payload?.[0]?.payload?.endpoint ?? 'Request')}
              formatter={value=>[String(value)+' ms','Response time']}/>
            <Bar dataKey="latency" radius={[4,4,0,0]} isAnimationActive={false}>
              {latencyChart.map(r=><Cell key={r.id} fill={r.status>=400?'#F87171':'#00D9FF'}/>)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div> : <div className="ad-tip muted">No requests match this filter in the recent history. Disable the filter or perform a research operation, then refresh.</div>}
      <details className="technical-details" style={{marginTop:18}}>
        <summary>Recent request details ({recent.length} shown)</summary>
        <div className="ad-list">{recent.map((r,i)=><div className="ad-request" key={r.timestamp+'-'+i}>
          <div><strong>{r.method} {shortEndpoint(r.endpoint)}</strong><small>{dateText(r.timestamp)}</small></div>
          <span className={'status-badge '+(r.status_code>=400?'danger':'success')}>HTTP {r.status_code}</span>
          <span className="ad-duration">{secondsText(r.duration_seconds)}</span>
        </div>)}</div>
      </details>
    </section>}
    {cache && <section className="agentic-panel">
      <div className="ad-row"><Database size={20}/><h2>Publication integrity cache</h2></div>
      <p className="muted">Recent publication-integrity checks can be reused within the backend cache lifetime.</p>
      <div className="ad-grid">
        <Stat label="Cached publications" value={numberText(cache.cached_publications)} hint={'Capacity: '+numberText(cache.maximum_cache_size)}/>
        <Stat label="Cache hits" value={numberText(cache.cache_hits)}/>
        <Stat label="Cache misses" value={numberText(cache.cache_misses)}/>
        <Stat label="Cache hit rate" value={cacheTotal>0?percentText(cache.hit_rate):'No lookups yet'}/>
      </div>
      {cacheTotal>0&&<><div className="ad-track" aria-label="Cache hit and miss proportions"><span style={{width:cacheShare+'%',background:'#10B981'}}/><span style={{width:(100-cacheShare)+'%',background:'#F59E0B'}}/></div><div className="ad-row ad-spread"><span>Hits</span><span>Misses</span></div></>}
      <p className="muted">Cache lifetime: {numberText(cache.ttl_seconds)} seconds. These statistics refer to integrity checks, not the entire research system.</p>
    </section>}
    <section className="agentic-panel">
      <div className="ad-row"><Cpu size={20}/><h2>Research workflow analytics</h2></div>
      <p className="muted">Enter an existing agentic research session ID to view its recorded token consumption, cost, status and execution logs.</p>
      <form className="ad-form" onSubmit={lookupWorkflow}>
        <label className="ad-field">Research session / thread ID<input className="ad-input" value={thread} onChange={e=>setThread(e.target.value)} required placeholder="Paste a research thread ID" disabled={workflowBusy}/></label>
        <button className="primary-button" disabled={workflowBusy||!thread.trim()}><Search size={16}/> {workflowBusy?'Loading…':'Load workflow'}</button>
      </form>
      {workflowError&&<div className="warning-message" role="alert">{workflowError}</div>}
      {workflow&&<>
        <div className="ad-row"><span className="neutral-badge">{statusText(workflow.status)}</span><span className="muted">Current agent: {statusText(workflow.current_agent)}</span></div>
        <p className="muted">Session: {workflowThread}</p>
        {thread.trim()!==workflowThread&&<div className="warning-message">The displayed analytics belong to the previous session.</div>}
        <div className="ad-grid">
          <Stat label="LLM input tokens" value={numberText(workflow.input_tokens)}/>
          <Stat label="LLM output tokens" value={numberText(workflow.output_tokens)}/>
          <Stat label="Total LLM tokens" value={numberText(workflow.total_tokens)}/>
          <Stat label="Embedding tokens" value={numberText(workflow.embedding_tokens)}/>
          <Stat label="Estimated cost" value={typeof workflow.estimated_cost==='number'&&Number.isFinite(workflow.estimated_cost)?'$'+workflow.estimated_cost.toFixed(6):'Not available'} hint="Backend estimate; not a billing invoice" icon={<Wallet size={18}/>}/>
          <Stat label="Retry attempts" value={numberText(workflow.retry_count)}/>
          <Stat label="Papers retrieved" value={numberText(workflow.papers_retrieved)}/>
          <Stat label="Evidence retrieved" value={numberText(workflow.evidence_retrieved)}/>
        </div>
        {!!workflow.errors?.length&&<div className="warning-message"><strong><AlertTriangle size={16}/> Workflow warnings</strong><ul>{[...new Set(workflow.errors)].map(e=><li key={e}>{e}</li>)}</ul></div>}
        <details className="technical-details">
          <summary>Execution logs ({workflow.execution_logs?.length??0})</summary>
          <div className="ad-list">{(workflow.execution_logs??[]).map((log,i)=><div className="ad-log" key={i}><small>{String(i+1).padStart(2,'0')}</small> {log}</div>)}</div>
        </details>
      </>}
    </section>
  </div>
}
