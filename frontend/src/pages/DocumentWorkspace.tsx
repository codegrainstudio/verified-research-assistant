import { useState } from 'react'
import type { FormEvent } from 'react'

import {
  FileText,
  UploadCloud,
  Search,
  ShieldCheck,
  LoaderCircle,
  Download,
  CheckCircle2,
  TriangleAlert,
  Bot,
  X,
} from 'lucide-react'

import { Link } from 'react-router-dom'
import { toast } from 'sonner'

import api from '../services/api'


interface UploadedDocument {
  upload_id: string
  filename: string
  total_pages: number
  size_bytes: number
  status: string
}

interface Evidence {
  evidence_id: string
  source_title: string
  source_url: string | null
  source_doi?: string | null
  passage: string
  page_number: number | null
}

interface AuditSuggestion {
  claim_id: string
  page_number: number
  original_text: string
  verification_status: string
  suggested_action: string
  reason: string
  evidence_ids: string[]
}

interface EvidenceBundle {
  claim_id: string
  evidence: Evidence[]
}

interface AuditResult {
  session_id: string | null
  status: string
  suggestions: AuditSuggestion[]
  evidence_bundles: EvidenceBundle[]
  errors: string[]
}

interface CorrectionDecision {
  claim_id: string
  action: string
  reason: string
  replacement_text: string | null
  approved_evidence_ids: string[]
}

interface CorrectedDocument {
  filename: string
  corrected_text: string
  total_changes: number
  total_pages: number
}


function formatStatus(value: string) {
  return value.replaceAll('_', ' ')
}


export default function DocumentWorkspace({
  mode,
}: {
  mode: 'assistant' | 'audit'
}) {

  const isAudit = mode === 'audit'

  const [file, setFile] = useState<File | null>(null)

  const [uploaded, setUploaded] =
    useState<UploadedDocument | null>(null)

  const [documentId, setDocumentId] = useState('')

  const [permission, setPermission] = useState(false)

  const [query, setQuery] = useState('')

  const [evidence, setEvidence] = useState<Evidence[]>([])

  const [searched, setSearched] = useState(false)

  const [sourceTitle, setSourceTitle] = useState('')

  const [sourceDoi, setSourceDoi] = useState('')

  const [maxClaims, setMaxClaims] = useState(5)

  const [audit, setAudit] = useState<AuditResult | null>(null)

  const [decisions, setDecisions] = useState<
    Record<string, CorrectionDecision>
  >({})

  const [corrected, setCorrected] =
    useState<CorrectedDocument | null>(null)

  const [busy, setBusy] = useState<string | null>(null)

  const [error, setError] = useState('')

  const [dragging, setDragging] = useState(false)


  function selectFile(selected?: File) {

    if (!selected) return

    if (!selected.name.toLowerCase().endsWith('.pdf')) {

      toast.error('Select a valid PDF file.')

      return
    }

    if (selected.size > 20 * 1024 * 1024) {

      toast.error('Maximum PDF size is 20 MB.')

      return
    }

    setFile(selected)
    setUploaded(null)
    setDocumentId('')
    setEvidence([])
    setSearched(false)
    setAudit(null)
    setCorrected(null)
    setDecisions({})
    setPermission(false)
    setError('')
  }


  async function uploadPDF() {

    if (!file || busy) return

    setBusy('upload')
    setError('')

    try {

      const data = new FormData()

      data.append('file', file)

      const response = await api.post(
        '/documents/upload',
        data,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        }
      )

      setUploaded(response.data)

      toast.success('PDF uploaded successfully.')

    } catch {

      setError('PDF upload failed.')

      toast.error('Unable to upload PDF.')

    } finally {

      setBusy(null)

    }
  }


  async function indexDocument() {

    if (!uploaded || !permission || busy) return

    setBusy('index')
    setError('')

    try {

      const response = await api.post(

        `/documents/${uploaded.upload_id}/index`,

        {
          allow_external_processing: true,
        }

      )

      if (!response.data.document_id) {

        throw new Error('Document indexing did not return an ID.')

      }

      setDocumentId(response.data.document_id)

      toast.success('PDF indexed successfully.')

    } catch {

      setError('Unable to index this document.')

      toast.error('Document indexing failed.')

    } finally {

      setBusy(null)

    }
  }


  async function searchEvidence(event: FormEvent) {

    event.preventDefault()

    if (
      !documentId ||
      !query.trim() ||
      !permission ||
      busy
    ) return

    setBusy('search')
    setError('')
    setEvidence([])
    setSearched(false)

    try {

      const response = await api.post(

        '/documents/search',

        {
          document_id: documentId,
          query: query.trim(),
          limit: 5,
          allow_external_processing: true,
        }

      )

      setEvidence(response.data.evidence || [])

      setSearched(true)

      toast.success('Document evidence retrieved.')

    } catch {

      setError('Document evidence retrieval failed.')

    } finally {

      setBusy(null)

    }
  }


  async function prepareAudit() {

    if (!uploaded || !permission || busy) return

    setBusy('audit')
    setError('')
    setCorrected(null)
    setAudit(null)
    setDecisions({})

    try {

      const response = await api.post(

        '/audit/prepare',

        {
          upload_id: uploaded.upload_id,
          source_title: sourceTitle.trim() || null,
          source_doi: sourceDoi.trim() || null,
          max_chunks: 3,
          max_claims: maxClaims,
          evidence_limit: 3,
          allow_external_search: true,
        }

      )

      setAudit(response.data)

      if (response.data.session_id) {

        toast.success('Audit ready for human review.')

      } else {

        toast.warning(
          `Audit status: ${formatStatus(response.data.status)}`
        )

      }

    } catch {

      setError('Document audit preparation failed.')

    } finally {

      setBusy(null)

    }
  }


  function updateDecision(
    claimId: string,
    changes: Partial<CorrectionDecision>
  ) {

    setDecisions(previous => ({

      ...previous,

      [claimId]: {

        ...previous[claimId],

        ...changes,

        claim_id: claimId,

        action: changes.action ?? previous[claimId]?.action ?? '',

        reason: changes.reason ?? previous[claimId]?.reason ?? '',

        replacement_text: changes.replacement_text ?? previous[claimId]?.replacement_text ?? null,

        approved_evidence_ids: changes.approved_evidence_ids ?? previous[claimId]?.approved_evidence_ids ?? [],

      },

    }))
  }


  function toggleEvidence(
    claimId: string,
    evidenceId: string
  ) {

    const selected =
      decisions[claimId]?.approved_evidence_ids || []

    updateDecision(claimId, {

      approved_evidence_ids: selected.includes(evidenceId)

        ? selected.filter(id => id !== evidenceId)

        : [...selected, evidenceId],

    })
  }


  async function completeAudit() {

    if (!audit?.session_id || busy) return

    const reviewDecisions = audit.suggestions.map(
      suggestion => decisions[suggestion.claim_id]
    )

    const incomplete = reviewDecisions.some(decision =>

      !decision?.action ||

      !decision.reason.trim() ||

      (
        decision.action === 'add_citation' &&
        decision.approved_evidence_ids.length === 0
      ) ||

      (
        decision.action === 'replace' &&
        (
          !decision.replacement_text?.trim() ||
          decision.approved_evidence_ids.length === 0
        )
      )

    )

    if (incomplete) {

      toast.warning(
        'Complete every claim decision before approval.'
      )

      return
    }

    setBusy('complete')
    setError('')

    try {

      const response = await api.post(

        `/audit/${audit.session_id}/complete`,

        {
          decisions: reviewDecisions,
        }

      )

      setCorrected(response.data.corrected_document)

      setAudit(previous => previous
        ? { ...previous, session_id: null }
        : null
      )

      toast.success('Approved document corrections applied.')

    } catch {

      setError(
        'Correction approval failed. Check your review decisions and selected evidence.'
      )

    } finally {

      setBusy(null)

    }
  }


  async function cancelAudit() {

    if (!audit?.session_id || busy) return

    setBusy('cancel')

    try {

      await api.post(
        `/audit/${audit.session_id}/cancel`
      )

      setAudit(null)
      setDecisions({})

      toast.info('Document review cancelled.')

    } catch {

      toast.error('Unable to cancel the review.')

    } finally {

      setBusy(null)

    }
  }


  async function exportCorrected(
    format: 'pdf' | 'docx'
  ) {

    if (!corrected || busy) return

    setBusy('export')

    try {

      const response = await api.post(

        '/export/document',

        {

          title: 'Corrected Research Document',

          content: corrected.corrected_text,

          file_format: format,

        },

        {
          responseType: 'blob',
        }

      )

      const url = URL.createObjectURL(response.data)

      const link = document.createElement('a')

      link.href = url

      link.download = `Corrected_Research_Document.${format}`

      document.body.appendChild(link)

      link.click()

      link.remove()

      window.setTimeout(
        () => URL.revokeObjectURL(url),
        1000
      )

      toast.success('Document exported.')

    } catch {

      toast.error('Export failed.')

    } finally {

      setBusy(null)

    }
  }


  return (

    <div className="document-workspace">

      <div className="module-heading">

        <div className="eyebrow discovery-eyebrow">

          {isAudit
            ? <ShieldCheck size={16} />
            : <FileText size={16} />
          }

          DOCUMENT INTELLIGENCE

        </div>

        <h1>
          {isAudit ? 'Document Auditor' : 'PDF Assistant'}
        </h1>

        <p>

          {isAudit
            ? 'Audit research claims and apply human-approved corrections.'
            : 'Retrieve precise evidence from research documents.'
          }

        </p>

      </div>

      <section className="agentic-panel">

        <div
          className={`upload-zone ${dragging ? 'dragging' : ''}`}
          onDragOver={event => {
            event.preventDefault()
            if (!busy) setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={event => {
            event.preventDefault()
            setDragging(false)
            if (!busy && !audit?.session_id) {
              selectFile(event.dataTransfer.files[0])
            }
          }}
        >

          <div className="preview-icon">
            <UploadCloud size={38} />
          </div>

          <h2>Upload research document</h2>

          <p>Drag and drop a PDF or browse your files.</p>

          <label className="secondary-button upload-button">

            Browse PDF

            <input
              type="file"
              accept=".pdf,application/pdf"
              disabled={busy !== null || !!audit?.session_id}
              onChange={event =>
                selectFile(event.target.files?.[0])
              }
            />

          </label>

          <small className="muted">
            Maximum 20 MB · 200 pages
          </small>

        </div>

        {file && (

          <div className="selected-file">

            <FileText size={24} />

            <div>

              <strong>{file.name}</strong>

              <p>
                {(file.size / 1024 / 1024).toFixed(2)} MB
              </p>

            </div>

            <button
              className="primary-button"
              disabled={busy !== null || !!uploaded}
              onClick={() => void uploadPDF()}
            >

              {busy === 'upload' &&
                <LoaderCircle size={16} className="spinning" />
              }

              {uploaded ? 'Uploaded' : 'Upload document'}

            </button>

          </div>

        )}

      </section>

      {uploaded && (

        <section className="agentic-panel">

          <div className="document-success">

            <CheckCircle2 size={22} />

            <div>

              <strong>{uploaded.filename}</strong>

              <p>{uploaded.total_pages} pages uploaded</p>

            </div>

          </div>

          <label className="consent-panel">

            <input
              type="checkbox"
              checked={permission}
              disabled={busy !== null}
              onChange={event =>
                setPermission(event.target.checked)
              }
            />

            <span>

              I authorize external AI processing and,
              where applicable, academic database searches.

            </span>

          </label>

          {!isAudit && (

            <button
              className="primary-button"
              disabled={
                !permission ||
                busy !== null ||
                !!documentId
              }
              onClick={() => void indexDocument()}
            >

              {busy === 'index'
                ? <LoaderCircle size={18} className="spinning" />
                : <FileText size={18} />
              }

              {documentId
                ? 'Document indexed'
                : 'Index document'
              }

            </button>

          )}

          {isAudit && (

            <>

              <div className="filter-grid document-fields">

                <label className="form-field">

                  Original publication title

                  <input
                    value={sourceTitle}
                    onChange={event =>
                      setSourceTitle(event.target.value)
                    }
                    placeholder="Optional source title"
                    disabled={busy !== null || !!audit?.session_id}
                  />

                </label>

                <label className="form-field">

                  Original DOI

                  <input
                    value={sourceDoi}
                    onChange={event =>
                      setSourceDoi(event.target.value)
                    }
                    placeholder="Optional DOI"
                    disabled={busy !== null || !!audit?.session_id}
                  />

                </label>

                <label className="form-field">

                  Claims to verify

                  <select
                    value={maxClaims}
                    disabled={busy !== null || !!audit?.session_id}
                    onChange={event =>
                      setMaxClaims(Number(event.target.value))
                    }
                  >

                    {[2, 3, 5, 10].map(number => (

                      <option value={number} key={number}>
                        {number} claims
                      </option>

                    ))}

                  </select>

                </label>

              </div>

              <p className="muted audit-note">
                Initial audit is limited to three document chunks
                to control API usage. Provide the original title
                or DOI to help prevent self-reference.
              </p>

              <button
                className="primary-button"
                disabled={
                  !permission ||
                  busy !== null ||
                  !!audit?.session_id
                }
                onClick={() => void prepareAudit()}
              >

                {busy === 'audit'
                  ? <LoaderCircle size={18} className="spinning" />
                  : <ShieldCheck size={18} />
                }

                Start document audit

              </button>

            </>

          )}

        </section>

      )}

      {!isAudit && documentId && (

        <section className="agentic-panel">

          <form onSubmit={searchEvidence}>

            <label className="form-field">

              Ask about your document

              <textarea
                className="research-textarea"
                value={query}
                onChange={event => setQuery(event.target.value)}
                placeholder="What methodology did the authors use?"
                maxLength={2000}
                required
              />

            </label>

            <div className="approval-actions">

              <button
                className="primary-button"
                type="submit"
                disabled={!permission || busy !== null}
              >

                <Search size={17} />

                Retrieve evidence

              </button>

              {permission && query.trim() && (

                <Link

                  className="secondary-button"

                  to={
                    `/agentic?document_id=${
                      encodeURIComponent(documentId)
                    }&question=${
                      encodeURIComponent(query.trim())
                    }`
                  }

                >

                  <Bot size={17} />

                  Ask research agents

                </Link>

              )}

            </div>

          </form>

        </section>

      )}

      {busy && (

        <div className="search-loading" role="status">

          <LoaderCircle size={36} className="spinning" />

          <h2>
            Processing {formatStatus(busy)}...
          </h2>

          <p>
            Please wait while the backend completes the operation.
          </p>

        </div>

      )}

      {error && (

        <div className="warning-message">

          <TriangleAlert size={18} />

          {error}

        </div>

      )}

      {searched && (

        <section className="agentic-panel">

          <h2 className="document-section-title">
            Retrieved document evidence
          </h2>

          {evidence.length === 0 && (

            <p className="muted">
              No relevant passages were retrieved.
            </p>

          )}

          {evidence.map(item => (

            <article
              className="verified-claim"
              key={item.evidence_id}
            >

              <span className="status-badge success">

                {item.page_number !== null
                  ? `Page ${item.page_number}`
                  : 'Page unavailable'
                }

              </span>

              <h3>{item.source_title}</h3>

              <p>{item.passage}</p>

            </article>

          ))}

        </section>

      )}

      {audit && (

        <section className="agentic-panel">

          <div className="section-heading">

            <div>

              <h2>Claim review</h2>

              <p>Review evidence before applying corrections.</p>

            </div>

            <span className="neutral-badge">
              {formatStatus(audit.status)}
            </span>

          </div>

          {!!audit.errors?.length && (

            <div className="warning-message">

              <div>

                <strong>Audit warnings</strong>

                {[...new Set(audit.errors)].map(message => (

                  <p key={message}>{message}</p>

                ))}

              </div>

            </div>

          )}

          {audit.suggestions?.map(suggestion => {

            const decision = decisions[suggestion.claim_id]

            const bundle = audit.evidence_bundles.find(
              item => item.claim_id === suggestion.claim_id
            )

            return (

              <article
                className="audit-claim"
                key={suggestion.claim_id}
              >

                <div className="paper-badges">

                  <span className="neutral-badge">
                    {suggestion.claim_id}
                  </span>

                  <span className="neutral-badge">
                    Page {suggestion.page_number}
                  </span>

                  <span className={`status-badge ${
                    suggestion.verification_status === 'supported'
                      ? 'success'
                      : 'warning'
                  }`}>
                    {formatStatus(suggestion.verification_status)}
                  </span>

                </div>

                <h3>{suggestion.original_text}</h3>

                <p className="muted">{suggestion.reason}</p>

                <p className="audit-recommendation">

                  Suggested action:{' '}

                  {formatStatus(suggestion.suggested_action)}

                </p>

                <details className="technical-details">

                  <summary>Review supporting evidence</summary>

                  {bundle?.evidence.map(item => (

                    <blockquote
                      className="claim-quote"
                      key={item.evidence_id}
                    >

                      <strong>{item.source_title}</strong>

                      <p>{item.passage}</p>

                      {item.source_doi && (

                        <p className="paper-doi">
                          DOI: {item.source_doi}
                        </p>

                      )}

                      <label className="checkbox-field">

                        <input
                          type="checkbox"
                          disabled={busy !== null || !audit.session_id}
                          checked={
                            decision?.approved_evidence_ids.includes(
                              item.evidence_id
                            ) || false
                          }
                          onChange={() =>
                            toggleEvidence(
                              suggestion.claim_id,
                              item.evidence_id
                            )
                          }
                        />

                        Approve this evidence

                      </label>

                    </blockquote>

                  ))}

                  {!bundle?.evidence.length && (

                    <p className="muted">
                      No external evidence available.
                    </p>

                  )}

                </details>

                {audit.session_id && (

                  <div className="audit-decision">

                    <label className="form-field">

                      Your decision

                      <select
                        value={decision?.action || ''}
                        disabled={busy !== null}
                        onChange={event =>
                          updateDecision(
                            suggestion.claim_id,
                            {
                              action: event.target.value,
                              replacement_text: null,
                              approved_evidence_ids: [],
                            }
                          )
                        }
                      >

                        <option value="">Choose an action</option>

                        <option value="keep">Keep original claim</option>

                        {suggestion.verification_status === 'supported' && (

                          <option value="add_citation">
                            Add citation
                          </option>

                        )}

                        <option value="replace">
                          Replace claim
                        </option>

                        <option value="remove">
                          Remove claim
                        </option>

                      </select>

                    </label>

                    <label className="form-field">

                      Reason for decision

                      <input
                        value={decision?.reason || ''}
                        disabled={busy !== null}
                        onChange={event =>
                          updateDecision(
                            suggestion.claim_id,
                            { reason: event.target.value }
                          )
                        }
                        placeholder="Explain your decision..."
                      />

                    </label>

                    {decision?.action === 'replace' && (

                      <label className="form-field">

                        Replacement claim

                        <textarea
                          className="research-textarea"
                          value={decision.replacement_text || ''}
                          disabled={busy !== null}
                          onChange={event =>
                            updateDecision(
                              suggestion.claim_id,
                              {
                                replacement_text: event.target.value,
                              }
                            )
                          }
                        />

                      </label>

                    )}

                  </div>

                )}

              </article>

            )

          })}

          {audit.session_id && (

            <div className="approval-actions">

              <button
                className="primary-button"
                disabled={busy !== null}
                onClick={() => void completeAudit()}
              >

                <ShieldCheck size={17} />

                Approve and apply corrections

              </button>

              <button
                className="reject-button"
                disabled={busy !== null}
                onClick={() => void cancelAudit()}
              >

                <X size={17} />

                Cancel audit

              </button>

            </div>

          )}

        </section>

      )}

      {corrected && (

        <section className="agentic-panel">

          <div className="section-heading">

            <div>

              <h2>Corrected research document</h2>

              <p>
                {corrected.total_changes} approved changes.
                Original PDF preserved.
              </p>

            </div>

            <span className="status-badge success">
              Approved
            </span>

          </div>

          <div className="approval-actions">

            <button
              className="primary-button"
              disabled={busy !== null}
              onClick={() => void exportCorrected('pdf')}
            >
              <Download size={16} />
              Download PDF
            </button>

            <button
              className="secondary-button"
              disabled={busy !== null}
              onClick={() => void exportCorrected('docx')}
            >
              <Download size={16} />
              Download Word
            </button>

          </div>

          <div className="report-content">

            <p className="report-paragraph">
              {corrected.corrected_text}
            </p>

          </div>

        </section>

      )}

    </div>

  )
}