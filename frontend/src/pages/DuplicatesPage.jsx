import { useState, useEffect } from 'react'
import { listDuplicates, previewRepair, repairAll, repairDuplicates } from '../api/client'
import StatusBadge from '../components/ui/StatusBadge.jsx'
import LoadingSpinner from '../components/ui/LoadingSpinner.jsx'
import { AlertTriangle, Eye, Wrench, Shield } from 'lucide-react'

export default function DuplicatesPage() {
  const [groups, setGroups] = useState([])
  const [loading, setLoading] = useState(true)
  const [preview, setPreview] = useState(null)
  const [previewLoading, setPreviewLoading] = useState(false)
  const [repairing, setRepairing] = useState(false)
  const [repairResult, setRepairResult] = useState(null)

  const load = async () => {
    setLoading(true)
    try {
      const res = await listDuplicates()
      setGroups(res.data)
    } catch {}
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const showPreview = async (id) => {
    setPreviewLoading(true)
    setPreview(null)
    try {
      const res = await previewRepair(id)
      setPreview(res.data)
    } catch (err) {
      alert('Preview failed: ' + err.message)
    } finally {
      setPreviewLoading(false)
    }
  }

  const handleRepairAll = async () => {
    if (!confirm('Repair ALL pending duplicate groups? This cannot be undone.')) return
    setRepairing(true)
    try {
      const res = await repairAll()
      setRepairResult(res.data)
      load()
    } catch (err) {
      setRepairResult({ error: err.message })
    } finally {
      setRepairing(false)
    }
  }

  const handleRepairOne = async (groupId) => {
    if (!confirm(`Repair group #${groupId}?`)) return
    setRepairing(true)
    try {
      const res = await repairDuplicates([groupId])
      setRepairResult(res.data)
      setPreview(null)
      load()
    } catch (err) {
      setRepairResult({ error: err.message })
    } finally {
      setRepairing(false)
    }
  }

  const pending = groups.filter(g => ['pending','previewed'].includes(g.repair_status))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Duplicate Groups</h1>
          <p className="text-sm text-gray-500 mt-1">Evidence-based duplicate diagnosis and repair</p>
        </div>
        <button
          onClick={handleRepairAll}
          disabled={repairing || pending.length === 0}
          className="btn-danger flex items-center gap-2 text-sm"
        >
          <Shield className="w-4 h-4" />
          {repairing ? 'Repairing…' : `Repair All (${pending.length})`}
        </button>
      </div>

      {repairResult && (
        <div className={`px-4 py-3 rounded-lg text-sm border ${repairResult.error ? 'bg-red-50 border-red-200 text-red-700' : 'bg-green-50 border-green-200 text-green-800'}`}>
          {repairResult.error
            ? `Error: ${repairResult.error}`
            : `✅ Repaired ${repairResult.repaired_groups} groups, ${repairResult.repaired_records} records. Already done: ${repairResult.already_repaired}`
          }
        </div>
      )}

      {loading ? <LoadingSpinner /> : (
        <div className="card overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-gray-50 border-b">
                <tr className="text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                  {['ID','Order ID','Records','Classification','Confidence','Repair Status','Actions'].map(h => (
                    <th key={h} className="px-4 py-3">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {groups.map(g => (
                  <tr key={g.id} className="hover:bg-gray-50">
                    <td className="px-4 py-2.5 text-gray-400">#{g.id}</td>
                    <td className="px-4 py-2.5 font-mono font-medium text-blue-700">{g.order_id}</td>
                    <td className="px-4 py-2.5 text-center">
                      <span className="bg-red-100 text-red-700 text-xs font-bold px-2 py-0.5 rounded-full">{g.record_count}</span>
                    </td>
                    <td className="px-4 py-2.5"><StatusBadge status={g.classification} /></td>
                    <td className="px-4 py-2.5">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 bg-gray-100 rounded-full h-1.5">
                          <div className="bg-blue-500 h-1.5 rounded-full" style={{ width: `${g.confidence_score * 100}%` }} />
                        </div>
                        <span className="text-xs text-gray-500">{(g.confidence_score * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-2.5"><StatusBadge status={g.repair_status} /></td>
                    <td className="px-4 py-2.5">
                      <div className="flex gap-2">
                        <button
                          onClick={() => showPreview(g.id)}
                          className="flex items-center gap-1 text-xs px-2 py-1 rounded bg-blue-50 text-blue-700 hover:bg-blue-100"
                        >
                          <Eye className="w-3 h-3" /> Preview
                        </button>
                        {g.repair_status !== 'repaired' && (
                          <button
                            onClick={() => handleRepairOne(g.id)}
                            className="flex items-center gap-1 text-xs px-2 py-1 rounded bg-green-50 text-green-700 hover:bg-green-100"
                          >
                            <Wrench className="w-3 h-3" /> Repair
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {groups.length === 0 && (
                  <tr><td colSpan={7} className="px-4 py-8 text-center text-gray-400">No duplicate groups found. Upload a CSV and run detection.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Preview Modal */}
      {(previewLoading || preview) && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[80vh] overflow-y-auto">
            <div className="p-6 border-b flex items-center justify-between">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-orange-500" />
                Repair Preview
              </h2>
              <button onClick={() => setPreview(null)} className="text-gray-400 hover:text-gray-600 text-xl font-bold">×</button>
            </div>
            {previewLoading ? <LoadingSpinner /> : preview && (
              <div className="p-6 space-y-4">
                <div className="flex gap-3">
                  <span className="text-sm text-gray-500">Order ID:</span>
                  <span className="font-mono font-medium">{preview.order_id}</span>
                  <StatusBadge status={preview.classification} />
                </div>

                <div>
                  <h3 className="text-sm font-semibold text-green-700 mb-2">✅ Survivor (will be kept)</h3>
                  <div className="bg-green-50 border border-green-200 rounded-lg p-3 text-sm grid grid-cols-2 gap-2">
                    <div><span className="text-gray-500">ID:</span> #{preview.survivor.id}</div>
                    <div><span className="text-gray-500">Product:</span> {preview.survivor.product_name}</div>
                    <div><span className="text-gray-500">Total:</span> ${preview.survivor.total_amount}</div>
                    <div><span className="text-gray-500">Date:</span> {preview.survivor.order_date}</div>
                  </div>
                </div>

                <div>
                  <h3 className="text-sm font-semibold text-red-700 mb-2">🗑️ Duplicates (will be archived)</h3>
                  {preview.duplicates.map(d => (
                    <div key={d.id} className="bg-red-50 border border-red-100 rounded-lg p-3 text-sm grid grid-cols-2 gap-2 mb-2">
                      <div><span className="text-gray-500">ID:</span> #{d.id}</div>
                      <div><span className="text-gray-500">Product:</span> {d.product_name}</div>
                      <div><span className="text-gray-500">Total:</span> ${d.total_amount}</div>
                      <div><span className="text-gray-500">Date:</span> {d.order_date}</div>
                    </div>
                  ))}
                </div>

                <div className="flex gap-3 pt-2">
                  <button onClick={() => handleRepairOne(preview.group_id)} className="btn-primary flex-1 text-sm">
                    Confirm Repair
                  </button>
                  <button onClick={() => setPreview(null)} className="btn-secondary flex-1 text-sm">
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
