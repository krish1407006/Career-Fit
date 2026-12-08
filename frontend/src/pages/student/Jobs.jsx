import { useCallback, useEffect, useState } from 'react'
import { apiError } from '../../api/client'
import { applyToJob, fetchJobs } from '../../api/jobs'
import JobCard from '../../components/jobs/JobCard'

const PAGE_SIZE = 5

const JOB_TYPES = [
  ['', 'All types'],
  ['full_time', 'Full-time'],
  ['part_time', 'Part-time'],
  ['internship', 'Internship'],
  ['contract', 'Contract'],
]

function JobSkeleton() {
  return (
    <div className="card job-card skeleton-card" aria-hidden="true">
      <div className="job-card-top">
        <span className="skeleton skeleton-avatar" />
        <div className="job-card-head">
          <div className="job-card-titlewrap" style={{ width: '100%' }}>
            <span className="skeleton skeleton-line" style={{ width: '55%', height: 16 }} />
            <span className="skeleton skeleton-line" style={{ width: '35%', marginTop: 8 }} />
          </div>
        </div>
      </div>
      <div className="job-meta">
        <span className="skeleton skeleton-pill" />
        <span className="skeleton skeleton-pill" />
        <span className="skeleton skeleton-pill" />
      </div>
      <span className="skeleton skeleton-line" style={{ width: '92%' }} />
      <span className="skeleton skeleton-line" style={{ width: '70%' }} />
    </div>
  )
}

function EmptyState({ hasFilters, onClear }) {
  return (
    <div className="empty-state">
      <svg viewBox="0 0 24 24" width="46" height="46" fill="none" stroke="currentColor"
        strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
      <h3>{hasFilters ? 'No jobs match your filters' : 'No jobs posted yet'}</h3>
      <p className="muted">
        {hasFilters
          ? 'Try a different role, location or job type.'
          : 'Check back soon — new roles are added regularly.'}
      </p>
      {hasFilters && (
        <button className="btn btn-ghost btn-sm" onClick={onClear}>Clear filters</button>
      )}
    </div>
  )
}

export default function Jobs() {
  const [jobs, setJobs] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [filters, setFilters] = useState({ q: '', job_type: '', location: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [busyJob, setBusyJob] = useState(null)

  const load = useCallback(() => {
    const params = { page, page_size: PAGE_SIZE }
    Object.entries(filters).forEach(([k, v]) => {
      if (v) params[k] = v
    })
    setLoading(true)
    fetchJobs(params)
      .then((data) => {
        const rows = Array.isArray(data) ? data : data.results ?? []
        const total = Array.isArray(data) ? data.length : data.count ?? rows.length
        setJobs(rows)
        setCount(total)
        setError('')
      })
      .catch((e) => setError(apiError(e, 'Could not load jobs')))
      .finally(() => setLoading(false))
  }, [page, filters])

  useEffect(() => {
    const timer = setTimeout(load, 300)
    return () => clearTimeout(timer)
  }, [load])

  const setFilter = (key) => (e) => {
    setPage(1)
    setFilters((f) => ({ ...f, [key]: e.target.value }))
  }

  const hasFilters = Boolean(filters.q || filters.job_type || filters.location)

  const clearFilters = () => {
    setPage(1)
    setFilters({ q: '', job_type: '', location: '' })
  }

  const onApply = async (job) => {
    setBusyJob(job.id)
    setError('')
    try {
      await applyToJob(job.id)
      load()
    } catch (e) {
      setError(apiError(e, 'Could not apply'))
    } finally {
      setBusyJob(null)
    }
  }

  const pages = Math.max(1, Math.ceil(count / PAGE_SIZE))
  const firstShown = count === 0 ? 0 : (page - 1) * PAGE_SIZE + 1
  const lastShown = Math.min(page * PAGE_SIZE, count)

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Recommended jobs</h1>
          <p className="muted">
            Ranked by how many of your skills match each posting. Open a job for the
            full breakdown and eligibility.
          </p>
        </div>
        {!loading && (
          <span className="score-tag neutral">{count} live {count === 1 ? 'role' : 'roles'}</span>
        )}
      </div>

      {error && <div className="alert error">{error}</div>}

      <div className="filter-bar">
        <input
          className="search"
          placeholder="Search by role, company or location…"
          value={filters.q}
          onChange={setFilter('q')}
        />
        <select value={filters.job_type} onChange={setFilter('job_type')} aria-label="Job type">
          {JOB_TYPES.map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
        <input
          placeholder="Location"
          value={filters.location}
          onChange={setFilter('location')}
        />
      </div>

      {loading && !jobs.length ? (
        <div className="job-list">
          {Array.from({ length: PAGE_SIZE }).map((_, i) => <JobSkeleton key={i} />)}
        </div>
      ) : jobs.length ? (
        <>
          <div className="results-bar">
            <span className="results-count">
              {count > PAGE_SIZE
                ? `Showing ${firstShown}–${lastShown} of ${count}`
                : `${count} ${count === 1 ? 'role' : 'roles'}`}
            </span>
            <span className="results-sort">Sorted by <strong>best match</strong></span>
          </div>
          <div className="job-list">
            {jobs.map((j) => (
              <JobCard key={j.id} job={j} busy={busyJob === j.id} onApply={onApply} />
            ))}
          </div>
        </>
      ) : (
        <EmptyState hasFilters={hasFilters} onClear={clearFilters} />
      )}

      {pages > 1 && (
        <div className="pagination">
          <button
            className="btn btn-ghost btn-sm"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
          >
            ← Previous
          </button>
          <span className="muted small">
            Page {page} of {pages} · {count} jobs
          </span>
          <button
            className="btn btn-ghost btn-sm"
            disabled={page >= pages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  )
}
