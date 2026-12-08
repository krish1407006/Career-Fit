import { Link } from 'react-router-dom'
import SkillChips from './SkillChips'
import StatusBadge from './StatusBadge'
import CompanyAvatar from './CompanyAvatar'

const TYPE_LABELS = {
  full_time: 'Full-time',
  part_time: 'Part-time',
  internship: 'Internship',
  contract: 'Contract',
}

function MatchTag({ match }) {
  if (!match || match.score === null || match.score === undefined) return null
  const cls = match.score >= 70 ? 'ok' : match.score >= 40 ? 'warn' : 'bad'
  return <span className={`score-tag ${cls}`}>{match.score}% match</span>
}

function Icon({ children }) {
  return (
    <svg
      className="meta-icon" viewBox="0 0 24 24" width="15" height="15" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

function parseDate(value) {
  if (!value) return null
  const iso = String(value).slice(0, 10)
  const date = new Date(`${iso}T00:00:00`)
  return Number.isNaN(date.getTime()) ? null : date
}

function deadlineInfo(value) {
  const date = parseDate(value)
  if (!date) return null
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const days = Math.round((date - today) / 86400000)
  return {
    label: date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }),
    soon: days >= 0 && days <= 7,
  }
}

export default function JobCard({ job, onApply, busy }) {
  const deadline = deadlineInfo(job.application_deadline)
  const typeLabel = TYPE_LABELS[job.job_type] || job.job_type?.replace('_', ' ')

  return (
    <div className="card job-card">
      <div className="job-card-top">
        <CompanyAvatar name={job.company_name} />
        <div className="job-card-head">
          <div className="job-card-titlewrap">
            <h3>
              <Link to={`/student/jobs/${job.id}`} className="job-title-link">
                {job.title}
              </Link>
            </h3>
            <p className="job-company">{job.company_name}</p>
          </div>
          <div className="job-card-badges">
            {deadline?.soon && <span className="flag flag-closing">Closing soon</span>}
            {job.match && <MatchTag match={job.match} />}
          </div>
        </div>
      </div>

      <div className="job-meta">
        {job.location && (
          <span className="meta-pill">
            <Icon>
              <path d="M12 21s-6-5.3-6-10a6 6 0 1 1 12 0c0 4.7-6 10-6 10z" />
              <circle cx="12" cy="11" r="2.5" />
            </Icon>
            {job.location}
          </span>
        )}
        {job.salary_range && (
          <span className="meta-pill salary">
            <Icon>
              <rect x="2" y="6" width="20" height="12" rx="2" />
              <circle cx="12" cy="12" r="2.5" />
              <path d="M6 12h.01M18 12h.01" />
            </Icon>
            {job.salary_range}
          </span>
        )}
        {typeLabel && (
          <span className="meta-pill">
            <Icon>
              <rect x="3" y="7" width="18" height="13" rx="2" />
              <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18" />
            </Icon>
            {typeLabel}
          </span>
        )}
        {job.experience_required && (
          <span className="meta-pill">
            <Icon>
              <circle cx="12" cy="12" r="9" />
              <path d="M12 7v5l3 2" />
            </Icon>
            {job.experience_required}
          </span>
        )}
      </div>

      <p className="summary job-summary">{job.description}</p>

      <SkillChips skills={job.skills_required} />
      {job.match && job.match.skill_gap?.missing?.length > 0 && (
        <p className="muted small job-missing">
          Missing: {job.match.skill_gap.missing.join(', ')}
        </p>
      )}

      <div className="job-card-foot">
        <div className="job-foot-left">
          {deadline && (
            <span className={`foot-item${deadline.soon ? ' foot-urgent' : ''}`}>
              <Icon>
                <rect x="3" y="5" width="18" height="16" rx="2" />
                <path d="M16 3v4M8 3v4M3 11h18" />
              </Icon>
              Apply by {deadline.label}
            </span>
          )}
          {job.openings > 1 && (
            <span className="foot-item">
              <Icon>
                <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                <circle cx="9" cy="7" r="4" />
                <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
              </Icon>
              {job.openings} openings
            </span>
          )}
        </div>
        <div className="job-actions">
          <Link className="btn btn-ghost btn-sm" to={`/student/jobs/${job.id}`}>
            View details
          </Link>
          {job.applied ? (
            <StatusBadge status={job.application_status} />
          ) : (
            <button
              className="btn btn-primary btn-sm"
              onClick={() => onApply(job)}
              disabled={busy}
            >
              {busy ? 'Applying…' : 'Apply'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
