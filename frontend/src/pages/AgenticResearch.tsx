import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import {
  Bot,
  BrainCircuit,
  Search,
  ShieldCheck,
  FileText,
  Check,
  X,
  LoaderCircle,
  Play,
  Pencil,
  Activity,
  Cpu,
  Wallet,
  Download,
  RefreshCw,
} from 'lucide-react'

import { toast } from 'sonner'
import api from '../services/api'
import { useSearchParams } from 'react-router-dom'

interface ResearchTask {
  task_id: string
  question: string
  keywords: string[]
  tool: string
}

interface ResearchPlan {
  research_question: string
  objective: string
  tasks: ResearchTask[]
  requires_approval: boolean
}

interface VerifiedClaim {
  claim_id: string
  claim: string
  status: string
  explanation: string
  evidence_ids: string[]
  supporting_quotes: Record<string, string>[]
}

interface WorkflowState {
  research_question: string
  research_plan: ResearchPlan | null
  approved: boolean
  input_valid: boolean
  clarification_message: string | null
  execution_logs: string[]
  errors: string[]
  verified_claims: VerifiedClaim[]
  unsupported_claims: string[]
  retry_count: number
  total_tokens: number
  embedding_tokens: number
  estimated_cost: number
  final_report: Record<string, unknown> | null
}

interface WorkflowResponse {
  thread_id: string
  status: string
  current_agent: string
  awaiting_approval: boolean
  next_nodes: string[]
  state: WorkflowState
}

interface WorkflowAnalytics {
  current_agent: string
  status: string
  execution_logs: string[]
  errors: string[]
  retry_count: number
  total_tokens: number
  embedding_tokens: number
  estimated_cost: number
  papers_retrieved: number
  evidence_retrieved: number
}


const agents = [
  {
    id: 'guardrails',
    name: 'Input Guardrails',
    icon: ShieldCheck,
    description: 'Validates research input',
  },
  {
    id: 'planner',
    name: 'Planner',
    icon: BrainCircuit,
    description: 'Creates research strategy',
  },
  {
    id: 'human_review',
    name: 'Human Review',
    icon: Check,
    description: 'Requires explicit approval',
  },
  {
    id: 'researcher',
    name: 'Researcher',
    icon: Search,
    description: 'Retrieves academic evidence',
  },
  {
    id: 'verifier',
    name: 'Verifier',
    icon: ShieldCheck,
    description: 'Validates factual claims',
  },
  {
    id: 'writer',
    name: 'Writer',
    icon: FileText,
    description: 'Generates research report',
  },
]


function formatStatus(status: string) {
  return status.replaceAll('_', ' ')
}


// Render structured backend reports without assuming
// that every report has exactly the same fields.
function renderReport(value: unknown): ReactNode {

  if (value === null || value === undefined || value === '') {
    return null
  }

  if (typeof value === 'string') {
    return <p className="report-paragraph">{value}</p>
  }

  if (typeof value === 'number' || typeof value === 'boolean') {
    return <span>{String(value)}</span>
  }

  if (Array.isArray(value)) {
    return (
      <div className="report-items">

        {value.map((item, index) => (
          <div key={index}>
            {renderReport(item)}
          </div>
        ))}

      </div>
    )
  }

  if (typeof value !== 'object') return null

  const report = value as Record<string, unknown>
  // Citation numbers correspond to ordered evidence references
  const citationReferences = Array.isArray(
    report.evidence_references
  )
    ? report.evidence_references
    : []

  // Fields displayed in the main academic report
  const mainFields = [
    'title',
    'summary',
    'introduction',
    'findings',
    'discussion',
    'conclusion',
    'limitations',
  ]

  const technicalFields = Object.entries(report).filter(
    ([key, item]) =>
      !mainFields.includes(key) &&
      key !== 'references' &&
      item !== null &&
      item !== undefined &&
      item !== ''
  )

  return (

    <div className="professional-report">

      {typeof report.title === 'string' && (

        <h1 className="professional-report-title">
          {report.title}
        </h1>

      )}

      {mainFields
        .filter(key => key !== 'title')
        .map(key => {

          const content = report[key]

          if (!content) return null

          return (

            <section
              className="professional-report-section"
              key={key}
            >

              <h2>
                {key === 'summary'
                  ? 'Executive Summary'
                  : formatStatus(key)}
              </h2>

              {renderReport(content)}

            </section>

          )
        })}

      {citationReferences.length > 0 && (

        <section className="professional-report-section">

          <h2>References</h2>

          {citationReferences.map((item, index) => {

            const reference =
              typeof item === 'object' && item !== null
                ? item as Record<string, unknown>
                : null

            const title = reference
              ? reference.title ||
                reference.source_title ||
                reference.citation
              : item

            const doi = reference
              ? reference.doi || reference.source_doi
              : null

            return (

              <article
                className="professional-reference"
                key={index}
              >

                <span className="reference-number">
                  [{index + 1}]
                </span>

                <div>

                  <p>
                    {typeof title === 'string'
                      ? title
                      : 'Reference details below'}
                  </p>

                  {typeof doi === 'string' && doi && (

                    <a
                      className="reference-link"
                      href={`https://doi.org/${encodeURI(
                        doi.replace(/^https?:\/\/doi\.org\//i, '')
                      )}`}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      DOI: {doi}
                    </a>

                  )}

                  {reference && (

                    <details className="technical-details">

                      <summary>
                        Reference metadata
                      </summary>

                      <pre>
                        {JSON.stringify(reference, null, 2)}
                      </pre>

                    </details>

                  )}

                </div>

              </article>

            )
          })}

        </section>

      )}

      {report.references != null &&
        !Array.isArray(report.references) && (

          <section className="professional-report-section">

            <h2>References</h2>

            {renderReport(report.references)}

          </section>

        )}

      {technicalFields.length > 0 && (

        <details className="technical-details">

          <summary>
            Technical verification details
          </summary>

          <p className="muted">
            Complete evidence, claim identifiers,
            source metadata and verification records.
          </p>

          <pre>
            {JSON.stringify(
              Object.fromEntries(technicalFields),
              null,
              2
            )}
          </pre>

        </details>

      )}

    </div>

  )
}


function reportToText(value: unknown): string {

  if (value === null || value === undefined) {
    return ''
  }

  if (Array.isArray(value)) {
    return value.map(reportToText).join('\n\n')
  }

  if (typeof value !== 'object') {
    return String(value)
  }

  const report = value as Record<string, unknown>

  const sections: string[] = []

  const mainFields = [
    'title',
    'summary',
    'introduction',
    'findings',
    'discussion',
    'conclusion',
    'limitations',
  ]

  for (const key of mainFields) {

    if (report[key]) {

      sections.push(
        `## ${key === 'summary'
          ? 'Executive Summary'
          : formatStatus(key)
        }\n\n${reportToText(report[key])}`
      )

    }

  }

  // Preserve the exact numbering used in the report summary
  const references = Array.isArray(
    report.evidence_references
  )
    ? report.evidence_references
    : []

  if (references.length > 0) {

    sections.push('## References')

    references.forEach((item, index) => {

      const reference = item as Record<string, unknown>

      const title = String(
        reference.source_title || 'Untitled source'
      )

      const doi = reference.source_doi

      const url = reference.source_url

      let citation = `[${index + 1}] ${title}`

      if (doi) {
        citation += `\nDOI: ${doi}`
      } else if (url) {
        citation += `\nSource: ${url}`
      }

      if (reference.page_number) {
        citation += `\nPage: ${reference.page_number}`
      }

      sections.push(citation)

    })

  }

  return sections.join('\n\n')
}


export default function AgenticResearch() {

  const [searchParams] = useSearchParams()
  const documentId = searchParams.get('document_id')

  const [question, setQuestion] = useState(
    () => searchParams.get('question') || ''
  )

  const [workflow, setWorkflow] =
    useState<WorkflowResponse | null>(null)

  const [analytics, setAnalytics] =
    useState<WorkflowAnalytics | null>(null)

  const [editedPlan, setEditedPlan] =
    useState<ResearchPlan | null>(null)

  const [editing, setEditing] = useState(false)

  const [busy, setBusy] = useState<
    'starting' | 'running' | 'rejecting' | 'loading' | null
  >(null)

  const [sessionId, setSessionId] = useState(
    () => localStorage.getItem('vra-last-thread') || ''
  )

  const [error, setError] = useState('')


  // Poll actual checkpoint data while approved research runs
  useEffect(() => {

    if (!workflow?.thread_id || busy !== 'running') {
      return
    }

    let active = true

    async function poll() {

      try {

        const response = await api.get(
          `/analytics/workflow/${workflow!.thread_id}`
        )

        if (active) {
          setAnalytics(response.data)
        }

      } catch {
        // Temporary polling errors must not restart research
      }

    }

    void poll()

    const interval = window.setInterval(poll, 3500)

    return () => {
      active = false
      window.clearInterval(interval)
    }

  }, [workflow?.thread_id, busy])


  function saveSession(data: WorkflowResponse) {

    setWorkflow(data)
    setSessionId(data.thread_id)

    localStorage.setItem(
      'vra-last-thread',
      data.thread_id
    )
  }


  async function startResearch(event: FormEvent) {

    event.preventDefault()

    if (!question.trim()) return

    setBusy('starting')
    setError('')
    setAnalytics(null)
    setWorkflow(null)
    setEditing(false)
    setEditedPlan(null)

    try {

      const response = await api.post(
        '/workflow/start',
        {
          question: question.trim(),
          document_id: documentId || null,
        }
      )

      saveSession(response.data)

      if (response.data.awaiting_approval) {

        toast.success('Research plan ready for approval.')

      } else {

        toast.info(
          `Workflow: ${formatStatus(response.data.status)}`
        )

      }

    } catch {

      setError(
        'Unable to generate a research plan. Check backend connectivity.'
      )

      toast.error('Research planning failed.')

    } finally {

      setBusy(null)

    }
  }


  async function approveResearch() {

    if (!workflow?.awaiting_approval) return

    setBusy('running')
    setError('')
    setAnalytics(null)

    try {

      const response = await api.post(

        `/workflow/${workflow.thread_id}/approve`,

        editing && editedPlan
          ? { edited_plan: editedPlan }
          : {}

      )

      saveSession(response.data)

      setEditing(false)

      if (response.data.state.final_report) {

        toast.success('Research report generated.')

      } else {

        toast.info(
          `Workflow: ${formatStatus(response.data.status)}`
        )

      }

    } catch {

      setError(
        'Research request failed or timed out. Reload the session before attempting again.'
      )

      toast.error('Unable to complete research request.')

      // Recover the latest checkpoint if available
      try {

        const response = await api.get(
          `/workflow/${workflow.thread_id}`
        )

        saveSession(response.data)

      } catch {
        // Keep the current session ID for manual recovery
      }

    } finally {

      setBusy(null)

    }
  }


  async function rejectResearch() {

    if (!workflow?.awaiting_approval) return

    setBusy('rejecting')

    try {

      const response = await api.post(

        `/workflow/${workflow.thread_id}/reject`

      )

      saveSession(response.data)

      setEditing(false)

      toast.info('Research plan rejected.')

    } catch {

      toast.error('Unable to reject research plan.')

    } finally {

      setBusy(null)

    }
  }


  async function loadSession() {

    if (!sessionId.trim()) return

    setBusy('loading')
    setError('')

    try {

      const response = await api.get(

        `/workflow/${encodeURIComponent(sessionId.trim())}`

      )

      saveSession(response.data)

      setQuestion(response.data.state.research_question)

      setEditing(false)
      setEditedPlan(null)
      setAnalytics(null)

      toast.success('Research session restored.')

    } catch {

      toast.error('Research session not found.')

    } finally {

      setBusy(null)

    }
  }


  function beginEditing() {

    const plan = workflow?.state.research_plan

    if (!plan) return

    setEditedPlan(structuredClone(plan))

    setEditing(true)
  }


  function updateTask(
    index: number,
    field: 'question' | 'keywords',
    value: string
  ) {

    setEditedPlan(previous => {

      if (!previous) return previous

      return {

        ...previous,

        tasks: previous.tasks.map((task, taskIndex) => {

          if (taskIndex !== index) return task

          if (field === 'keywords') {

            return {
              ...task,
              keywords: value.split(','),
            }

          }

          return {
            ...task,
            question: value,
          }

        }),

      }

    })
  }


  async function exportReport(
    fileFormat: 'pdf' | 'docx'
  ) {

    const report = workflow?.state.final_report

    if (!report) return

    try {

      const response = await api.post(

        '/export/document',

        {

          title: 'Verified Research Report',

          content: reportToText(report),

          file_format: fileFormat,

        },

        { responseType: 'blob' }

      )

      const blobUrl = URL.createObjectURL(response.data)

      const link = document.createElement('a')

      link.href = blobUrl

      link.download = `Verified_Research_Report.${fileFormat}`

      document.body.appendChild(link)

      link.click()

      link.remove()

      window.setTimeout(
        () => URL.revokeObjectURL(blobUrl),
        1000
      )

      toast.success('Research report downloaded.')

    } catch {

      toast.error('Report export failed.')

    }
  }


  const state = workflow?.state

  // Show checkpoint analytics only during active execution
  const live = busy === 'running' ? analytics : null

  const currentAgent =
    live?.current_agent || workflow?.current_agent || 'none'

  const logs =
    live?.execution_logs || state?.execution_logs || []

  const errors =
    live?.errors || state?.errors || []

  const displayPlan =
    editing ? editedPlan : state?.research_plan

  const cost =
    live?.estimated_cost ?? state?.estimated_cost ?? 0

  const tokens =
    live?.total_tokens ?? state?.total_tokens ?? 0

  const retries =
    live?.retry_count ?? state?.retry_count ?? 0


  return (
    <div className="agentic-page">

      <div className="module-heading">

        <div className="eyebrow discovery-eyebrow">
          <Bot size={16} />
          MULTI-AGENT INTELLIGENCE
        </div>

        <h1>Agentic Research</h1>

        <p>
          Plan, retrieve, verify and synthesize academic
          research with human oversight.
        </p>

      </div>

      <form
        className="agentic-panel"
        onSubmit={startResearch}
      >

        {documentId && (
          <div className="document-success">
            <FileText size={18} />
            <div>
              <strong>Indexed PDF attached</strong>
              <p>
                Research agents can retrieve evidence from this document.
              </p>
            </div>
          </div>
        )}

        <label className="form-field">

          Research question

          <textarea
            className="research-textarea"
            value={question}
            onChange={e => setQuestion(e.target.value)}
            placeholder="What would you like to investigate?"
            maxLength={2000}
            disabled={busy !== null}
            required
          />

        </label>

        <div className="agentic-actions">

          <span className="muted">
            Research execution requires human approval.
          </span>

          <button
            className="primary-button"
            type="submit"
            disabled={busy !== null || !!workflow?.awaiting_approval}
          >

            {busy === 'starting'
              ? <LoaderCircle size={18} className="spinning" />
              : <Play size={18} />
            }

            {busy === 'starting'
              ? 'Generating plan...'
              : 'Generate research plan'}

          </button>

        </div>

      </form>

      <div className="session-bar">

        <span>Persistent research session</span>

        <input
          aria-label="Research session ID"
          placeholder="Enter session ID..."
          value={sessionId}
          disabled={busy !== null}
          onChange={e => setSessionId(e.target.value)}
        />

        <button
          className="small-action"
          disabled={!sessionId.trim() || busy !== null}
          onClick={() => void loadSession()}
        >
          <RefreshCw size={15} />
          Restore session
        </button>

      </div>

      <div className="section-heading">
        <div>
          <h2>Agent workflow</h2>
          <p>Current execution stage from backend checkpoints.</p>
        </div>

        <span className="neutral-badge">
          {formatStatus(live?.status || workflow?.status || 'idle')}
        </span>
      </div>

      <div className="agent-flow">

        {agents.map(agent => {

          const active =
            currentAgent === agent.id ||
            (
              agent.id === 'human_review' &&
              workflow?.awaiting_approval &&
              busy !== 'running'
            )

          return (

            <article
              key={agent.id}
              className={`agent-node ${active ? 'active' : ''}`}
            >

              <div className="agent-node-icon">
                <agent.icon size={24} />
              </div>

              <strong>{agent.name}</strong>

              <span>{agent.description}</span>

              <small>
                {active ? 'Current stage' : 'Workflow stage'}
              </small>

            </article>

          )

        })}

      </div>

      {error && (
        <div className="warning-message">
          {error}
        </div>
      )}

      {state?.clarification_message && (
        <div className="warning-message">
          {state.clarification_message}
        </div>
      )}

      {displayPlan && (

        <section className="agentic-panel plan-panel">

          <div className="section-heading">

            <div>
              <h2>Generated research plan</h2>
              <p>Review the strategy before research execution.</p>
            </div>

            {workflow?.awaiting_approval && (

              <span className="status-badge warning">
                Awaiting approval
              </span>

            )}

          </div>

          <label className="form-field">

            Research objective

            {editing && editedPlan ? (

              <textarea
                className="research-textarea"
                value={editedPlan.objective}
                onChange={e => setEditedPlan({
                  ...editedPlan,
                  objective: e.target.value,
                })}
                disabled={busy !== null}
              />

            ) : (

              <p className="plan-objective">
                {displayPlan.objective}
              </p>

            )}

          </label>

          {displayPlan.tasks.map((task, index) => (

            <article
              key={task.task_id}
              className="research-task"
            >

              <div className="task-header">

                <span className="paper-number">
                  {task.task_id}
                </span>

                <span className="neutral-badge">
                  {formatStatus(task.tool)}
                </span>

              </div>

              {editing ? (

                <div className="task-edit">

                  <label className="form-field">

                    Research task

                    <textarea
                      className="research-textarea"
                      value={task.question}
                      onChange={e =>
                        updateTask(index, 'question', e.target.value)
                      }
                      disabled={busy !== null}
                    />

                  </label>

                  <label className="form-field">

                    Keywords (comma separated)

                    <input
                      value={task.keywords.join(',')}
                      onChange={e =>
                        updateTask(index, 'keywords', e.target.value)
                      }
                      disabled={busy !== null}
                    />

                  </label>

                </div>

              ) : (

                <>

                  <h3>{task.question}</h3>

                  <div className="source-chips">
                    {task.keywords.map((keyword, index) => (
                      <span
                        className="source-chip"
                        key={index}
                      >
                        {keyword}
                      </span>
                    ))}
                  </div>

                </>

              )}

            </article>

          ))}

          {workflow?.awaiting_approval && (

            <div className="approval-actions">

              <button
                className="primary-button"
                disabled={busy !== null}
                onClick={() => void approveResearch()}
              >
                <Check size={17} />
                {busy === 'running'
                  ? 'Research running...'
                  : 'Approve and execute'}
              </button>

              <button
                className="secondary-button"
                disabled={busy !== null}
                onClick={() => {
                  if (editing) {
                    setEditing(false)
                    setEditedPlan(null)
                  } else {
                    beginEditing()
                  }
                }}
              >
                <Pencil size={16} />
                {editing ? 'Discard edits' : 'Edit plan'}
              </button>

              <button
                className="reject-button"
                disabled={busy !== null}
                onClick={() => void rejectResearch()}
              >
                <X size={16} />
                Reject plan
              </button>

            </div>

          )}

        </section>

      )}

      {busy === 'running' && (

        <div className="search-loading" role="status">

          <LoaderCircle size={35} className="spinning" />

          <h2>Agents are processing your research</h2>

          <p>
            Retrieving evidence, verifying claims and preparing the report.
          </p>

          <div className="loading-track">
            <div />
          </div>

        </div>

      )}

      {workflow && (

        <>

          <div className="section-heading">
            <div>
              <h2>Execution analytics</h2>
              <p>Actual token usage and estimated API costs.</p>
            </div>
          </div>

          <div className="metrics-grid">

            {[
              {
                label: 'LLM tokens',
                value: tokens,
                icon: Cpu,
              },
              {
                label: 'Estimated cost',
                value: `$${cost.toFixed(6)}`,
                icon: Wallet,
              },
              {
                label: 'Adaptive retries',
                value: retries,
                icon: RefreshCw,
              },
              {
                label: 'Verified claims',
                value: state?.verified_claims?.filter(
                  claim => claim.status === 'supported'
                ).length || 0,
                icon: ShieldCheck,
              },
            ].map(metric => (

              <article
                key={metric.label}
                className="metric-card"
              >

                <div className="metric-icon cyan">
                  <metric.icon size={21} />
                </div>

                <p>{metric.label}</p>

                <h3>{metric.value}</h3>

              </article>

            ))}

          </div>

          <section className="agentic-panel activity-panel">

            <div className="section-heading">

              <div>
                <h2>
                  <Activity size={19} />
                  Agent activity
                </h2>

                <p>Checkpoint-based execution logs.</p>
              </div>

            </div>

            <div className="activity-log">

              {logs.length === 0 && (
                <p className="muted">No activity recorded yet.</p>
              )}

              {logs.map((message, index) => (

                <div
                  className="log-entry"
                  key={index}
                >

                  <span>{String(index + 1).padStart(2, '0')}</span>

                  <p>{message}</p>

                </div>

              ))}

            </div>

            {errors.length > 0 && (
              <div className="warning-message">
                <div>
                  <strong>Execution warnings</strong>

                  {errors.map((message, index) => (
                    <p key={index}>{message}</p>
                  ))}
                </div>
              </div>
            )}

          </section>

        </>

      )}

      {!!state?.verified_claims?.length && (

        <section className="agentic-panel claims-panel">

          <div className="section-heading">

            <div>

              <h2>Claim verification</h2>

              <p>Evidence-grounded scientific assessments.</p>

            </div>

          </div>

          {state.verified_claims.map(claim => (

            <article
              className="verified-claim"
              key={claim.claim_id}
            >

              <span
                className={`status-badge ${
                  claim.status === 'supported'
                    ? 'success'
                    : claim.status === 'contradicted'
                      ? 'danger'
                      : 'warning'
                }`}
              >
                {formatStatus(claim.status)}
              </span>

              <h3>{claim.claim}</h3>

              <p className="muted">{claim.explanation}</p>

              {claim.supporting_quotes?.map((quote, index) => (

                <blockquote
                  className="claim-quote"
                  key={index}
                >

                  <p>{quote.quote}</p>

                  <span>
                    {quote.source_title || quote.evidence_id}
                    {quote.page_number
                      ? ` · Page ${quote.page_number}`
                      : ''}
                  </span>

                  {quote.source_doi && (
                    <p className="paper-doi">
                      DOI: {quote.source_doi}
                    </p>
                  )}

                  {quote.integrity_status && (
                    <small className="muted">
                      Integrity: {formatStatus(quote.integrity_status)}
                    </small>
                  )}

                </blockquote>

              ))}

            </article>

          ))}

        </section>

      )}

      {state?.final_report && (

        <section className="agentic-panel final-report">

          <div className="section-heading">

            <div>

              <h2>Final research report</h2>

              <p>Generated from the completed research workflow.</p>

            </div>

          </div>

          <div className="approval-actions">

            <button
              className="primary-button"
              onClick={() => void exportReport('pdf')}
            >
              <Download size={16} />
              Download PDF
            </button>

            <button
              className="secondary-button"
              onClick={() => void exportReport('docx')}
            >
              <Download size={16} />
              Download Word
            </button>

          </div>

          <div className="report-content">

            {renderReport(state.final_report)}

          </div>

        </section>

      )}

    </div>
  )
}