import clsx from 'clsx'

const MAP = {
  active: 'bg-green-100 text-green-800',
  duplicate: 'bg-red-100 text-red-800',
  repaired: 'bg-blue-100 text-blue-800',
  archived: 'bg-gray-100 text-gray-700',
  pending: 'bg-yellow-100 text-yellow-800',
  previewed: 'bg-orange-100 text-orange-800',
  completed: 'bg-green-100 text-green-800',
  processing: 'bg-blue-100 text-blue-800',
  failed: 'bg-red-100 text-red-800',
  shipped: 'bg-purple-100 text-purple-800',
  exact_duplicate: 'bg-red-100 text-red-800',
  field_conflict: 'bg-orange-100 text-orange-800',
  stale_duplicate: 'bg-yellow-100 text-yellow-800',
  business_reorder: 'bg-purple-100 text-purple-800',
  unclassified: 'bg-gray-100 text-gray-700',
}

export default function StatusBadge({ status }) {
  const cls = MAP[status] ?? 'bg-gray-100 text-gray-700'
  return (
    <span className={clsx('badge', cls)}>
      {status?.replace(/_/g, ' ')}
    </span>
  )
}
