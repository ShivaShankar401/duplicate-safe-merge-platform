export default function LoadingSpinner({ size = 'md', label = 'Loading…' }) {
  const dim = { sm: 'w-4 h-4', md: 'w-8 h-8', lg: 'w-12 h-12' }[size]
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-12 text-gray-400">
      <div className={`${dim} border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin`} />
      <span className="text-sm">{label}</span>
    </div>
  )
}
