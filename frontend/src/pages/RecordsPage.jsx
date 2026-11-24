import { useState, useEffect, useCallback } from 'react'
import { listRecords, exportRecordsCSV } from '../api/client'
import StatusBadge from '../components/ui/StatusBadge.jsx'
import LoadingSpinner from '../components/ui/LoadingSpinner.jsx'
import { Search, Download, ChevronLeft, ChevronRight } from 'lucide-react'

export default function RecordsPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const PAGE_SIZE = 50

  const fetchRecords = useCallback(async () => {
    setLoading(true)
    try {
      const res = await listRecords({
        page,
        page_size: PAGE_SIZE,
        search: search || undefined,
        status: statusFilter || undefined,
      })
      setData(res.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }, [page, search, statusFilter])

  useEffect(() => { fetchRecords() }, [fetchRecords])

  const totalPages = data ? Math.ceil(data.total / PAGE_SIZE) : 1

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Records</h1>
          <p className="text-sm text-gray-500 mt-1">All ingested order records</p>
        </div>
        <button onClick={() => exportRecordsCSV(statusFilter || null)} className="btn-secondary flex items-center gap-2 text-sm">
          <Download className="w-4 h-4" /> Export CSV
        </button>
      </div>

      {/* Filters */}
      <div className="card flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-48">
          <Search className="absolute left-3 top-2.5 w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search order_id, name, email…"
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1) }}
            className="pl-9 pr-4 py-2 border border-gray-200 rounded-lg text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <select
          value={statusFilter}
          onChange={e => { setStatusFilter(e.target.value); setPage(1) }}
          className="border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="duplicate">Duplicate</option>
          <option value="repaired">Repaired</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      {/* Table */}
      <div className="card overflow-hidden p-0">
        {loading ? (
          <LoadingSpinner />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-gray-50 border-b">
                  <tr className="text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    {['ID','Order ID','Customer','Product','Category','Qty','Total','Date','Status','Record Status'].map(h => (
                      <th key={h} className="px-4 py-3">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {data?.results.map(r => (
                    <tr key={r.id} className="hover:bg-gray-50">
                      <td className="px-4 py-2.5 text-gray-400">#{r.id}</td>
                      <td className="px-4 py-2.5 font-mono font-medium text-blue-700">{r.order_id}</td>
                      <td className="px-4 py-2.5">{r.customer_name}</td>
                      <td className="px-4 py-2.5">{r.product_name}</td>
                      <td className="px-4 py-2.5 text-gray-500">{r.category}</td>
                      <td className="px-4 py-2.5">{r.quantity}</td>
                      <td className="px-4 py-2.5">${r.total_amount?.toFixed(2)}</td>
                      <td className="px-4 py-2.5 text-gray-500">{r.order_date}</td>
                      <td className="px-4 py-2.5"><StatusBadge status={r.status} /></td>
                      <td className="px-4 py-2.5"><StatusBadge status={r.record_status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between px-4 py-3 border-t text-sm text-gray-500">
              <span>{data?.total?.toLocaleString()} total records</span>
              <div className="flex items-center gap-2">
                <button onClick={() => setPage(p => Math.max(1, p-1))} disabled={page <= 1} className="p-1 rounded hover:bg-gray-100 disabled:opacity-30">
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <span>Page {page} / {totalPages}</span>
                <button onClick={() => setPage(p => Math.min(totalPages, p+1))} disabled={page >= totalPages} className="p-1 rounded hover:bg-gray-100 disabled:opacity-30">
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
