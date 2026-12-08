function initials(name = '') {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return '?'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function hue(name = '') {
  let h = 0
  for (let i = 0; i < name.length; i += 1) h = (h * 31 + name.charCodeAt(i)) % 360
  return h
}

export default function CompanyAvatar({ name = '', size = 48 }) {
  const h = hue(name)
  return (
    <span
      className="company-avatar"
      style={{
        width: size,
        height: size,
        fontSize: Math.round(size * 0.34),
        background: `linear-gradient(135deg, hsl(${h} 72% 56%), hsl(${(h + 45) % 360} 72% 44%))`,
      }}
      aria-hidden="true"
    >
      {initials(name)}
    </span>
  )
}
