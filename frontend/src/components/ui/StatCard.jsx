import clsx from 'clsx'

const VARIANTS = {
  blue: 'bg-blue-50 border-blue-200 text-blue-800',
  green: 'bg-green-50 border-green-200 text-green-800',
  yellow: 'bg-yellow-50 border-yellow-200 text-yellow-800',
  red: 'bg-red-50 border-red-200 text-red-800',
  purple: 'bg-purple-50 border-purple-200 text-purple-800',
  gray: 'bg-gray-50 border-gray-200 text-gray-800',
}

export default function StatCard({ label, value, icon: Icon, variant = 'blue', sub }) {
  return (
    <div className={clsx('card flex items-start gap-4 border', VARIANTS[variant])}>
      <div className={clsx('p-3 rounded-xl', `bg-${variant}-100`)}>
        <Icon className={clsx('w-5 h-5', `text-${variant}-600`)} />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-500">{label}</p>
        <p className="text-3xl font-bold mt-1">{value?.toLocaleString() ?? '—'}</p>
        {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
      </div>
    </div>
  )
}
