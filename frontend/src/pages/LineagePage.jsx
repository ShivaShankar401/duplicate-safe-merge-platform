import { useState, useEffect } from 'react'
import { getLineage } from '../api/client'
import LoadingSpinner from '../components/ui/LoadingSpinner.jsx'
import { GitBranch, Search } from 'lucide-react'

const OP_COLORS = {
  ingest: 'bg-blue-100 text-blue-700',
  detect: 'bg-yellow-100 text-yellow-700',
  repair: 'bg-green-100 text-green-700',
  preview: 'bg-purple-100 text-purple-700',
  export: 'bg-gray-100 text-gray-700',
}

export default function LineagePage() {
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [orderId, setOrderId] = useState('')
  const [inputVal, setInputVal] = useState('')

  const load = async (oid) => {
    setLoading(true)
    try {
      const res = await getLineage({ order_id: oid || undefined, limit: 200 })
      setEvents(res.data)
    } catch {}
    finally { setLoading(false) }
  }

  useEffect(() => { load(orderId) }, [orderId])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <GitBranch className="w-6 h-6 text-blue-600" /> Data Lineage
        </h1>
        <p className="text-sm text-gray-500 mt-1">Every mutation logged — ingest → detect → repair</p>
      </div>

      {/* Filter */}
      <div className="card flex gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-2.5 w-4 h-4 text-gray-400" />
          <input
            value={inputVal}
            onChange={e => setInputVal(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && setOrderId(inputVal)}
            placeholder="Filter by order_id…"
            className="pl-9 pr-4 py-2 border border-gray-200 rounded-lg text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <button onClick={() => setOrderId(inputVal)} className="btn-primary text-sm">Search</button>
        {orderId && <button onClick={() => { setOrderId(''); setInputVal('') }} className="btn-secondary text-sm">Clear</button>}
      </div>

      {loading ? <LoadingSpinner /> : (
        <div className="relative">
          {/* Timeline */}
          <div className="absolute left-6 top-0 bottom-0 w-0.5 bg-gray-100" />
          <div className="space-y-3 pl-14">
            {events.map(e => (
              <div key={e.id} className="relative">
                {/* Dot */}
                <div className="absolute -left-10 top-3 w-3 h-3 rounded-full bg-blue-400 border-2 border-white shadow" />
                <div className="card border-l-4 border-blue-200">
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <span className={`badge ${OP_COLORS[e.operation] ?? 'bg-gray-100 text-gray-700'}`}>
                      {e.operation}
                    </span>
                    <span className="text-xs text-gray-500">{e.entity_type} #{e.entity_id}</span>
                    {e.order_id && (
                      <span className="text-xs font-mono text-blue-700 bg-blue-50 px-2 py-0.5 rounded">{e.order_id}</span>
                    )}
                    <span className="text-xs text-gray-400 ml-auto">{new Date(e.created_at).toLocaleString()}</span>
                  </div>
                  {e.metadata && (
                    <pre className="text-xs text-gray-500 bg-gray-50 rounded p-2 overflow-x-auto mt-1">
                      {JSON.stringify(e.metadata, null, 2)}
                    </pre>
                  )}
                  {(e.before_state || e.after_state) && (
                    <div className="grid grid-cols-2 gap-2 mt-2">
                      <div>
                        <p className="text-xs font-semibold text-gray-400 mb-1">Before</p>
                        <pre className="text-xs bg-red-50 rounded p-2 overflow-x-auto">{JSON.stringify(e.before_state, null, 2)}</pre>
                      </div>
                      <div>
                        <p className="text-xs font-semibold text-gray-400 mb-1">After</p>
                        <pre className="text-xs bg-green-50 rounded p-2 overflow-x-auto">{JSON.stringify(e.after_state, null, 2)}</pre>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
            {events.length === 0 && (
              <div className="text-center text-gray-400 py-12">No lineage events found.</div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
