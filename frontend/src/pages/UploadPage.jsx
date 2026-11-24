import { useState, useRef } from 'react'
import { uploadCSV, listUploads, runDetection } from '../api/client'
import StatusBadge from '../components/ui/StatusBadge.jsx'
import { Upload, FileText, Zap } from 'lucide-react'

export default function UploadPage() {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [sessions, setSessions] = useState([])
  const [detecting, setDetecting] = useState(false)
  const [detectResult, setDetectResult] = useState(null)
  const fileRef = useRef()

  const loadSessions = async () => {
    try {
      const res = await listUploads()
      setSessions(res.data)
    } catch {}
  }

  useState(() => { loadSessions() }, [])

  const handleUpload = async () => {
    if (!file) return
    setUploading(true)
    setError(null)
    setResult(null)
    try {
      const res = await uploadCSV(file)
      setResult(res.data)
      setFile(null)
      fileRef.current.value = ''
      loadSessions()
    } catch (err) {
      setError(err.response?.data?.detail || err.message)
    } finally {
      setUploading(false)
    }
  }

  const handleDetect = async () => {
    setDetecting(true)
    setDetectResult(null)
    try {
      const res = await runDetection()
      setDetectResult(res.data)
    } catch (err) {
      setDetectResult({ error: err.message })
    } finally {
      setDetecting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Upload CSV</h1>
        <p className="text-sm text-gray-500 mt-1">Ingest order records from a CSV file.</p>
      </div>

      {/* Upload card */}
      <div className="card space-y-4">
        <div
          className="border-2 border-dashed border-gray-200 rounded-xl p-8 text-center cursor-pointer hover:border-blue-400 transition-colors"
          onClick={() => fileRef.current?.click()}
        >
          <Upload className="w-10 h-10 mx-auto text-gray-300 mb-3" />
          <p className="text-sm text-gray-600 font-medium">
            {file ? file.name : 'Click or drag a CSV file here'}
          </p>
          <p className="text-xs text-gray-400 mt-1">Max 50 MB · Must include order_id column</p>
          <input
            ref={fileRef}
            type="file"
            accept=".csv"
            className="hidden"
            onChange={e => setFile(e.target.files[0])}
          />
        </div>

        {file && (
          <div className="flex items-center justify-between bg-blue-50 border border-blue-200 rounded-lg px-4 py-3">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-blue-600" />
              <span className="text-sm font-medium text-blue-800">{file.name}</span>
              <span className="text-xs text-blue-500">({(file.size / 1024).toFixed(1)} KB)</span>
            </div>
            <button onClick={handleUpload} disabled={uploading} className="btn-primary text-sm">
              {uploading ? 'Uploading…' : 'Upload & Ingest'}
            </button>
          </div>
        )}

        {error && <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">⚠️ {error}</div>}

        {result && (
          <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg text-sm space-y-1">
            <p className="font-semibold">✅ Upload complete</p>
            <p>Total rows: {result.total_rows} · Ingested: {result.ingested_rows} · Skipped: {result.skipped_rows}</p>
          </div>
        )}
      </div>

      {/* Detection */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-semibold">Run Duplicate Detection</h2>
            <p className="text-xs text-gray-400 mt-0.5">Scans all records for shared order_id values and classifies them.</p>
          </div>
          <button onClick={handleDetect} disabled={detecting} className="btn-primary flex items-center gap-2 text-sm">
            <Zap className="w-4 h-4" />
            {detecting ? 'Detecting…' : 'Detect Now'}
          </button>
        </div>
        {detectResult && (
          <div className={`px-4 py-3 rounded-lg text-sm border ${detectResult.error ? 'bg-red-50 border-red-200 text-red-700' : 'bg-blue-50 border-blue-200 text-blue-800'}`}>
            {detectResult.error
              ? `Error: ${detectResult.error}`
              : `Groups created: ${detectResult.groups_created} · Updated: ${detectResult.groups_updated} · Records flagged: ${detectResult.records_flagged}`
            }
          </div>
        )}
      </div>

      {/* Upload history */}
      <div className="card">
        <h2 className="text-lg font-semibold mb-4">Upload History</h2>
        {sessions.length === 0 ? (
          <p className="text-sm text-gray-400">No uploads yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="text-left text-xs font-semibold text-gray-500 uppercase tracking-wide border-b">
                  <th className="pb-2 pr-4">ID</th>
                  <th className="pb-2 pr-4">File</th>
                  <th className="pb-2 pr-4">Total</th>
                  <th className="pb-2 pr-4">Ingested</th>
                  <th className="pb-2 pr-4">Status</th>
                  <th className="pb-2">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {sessions.map(s => (
                  <tr key={s.id} className="hover:bg-gray-50">
                    <td className="py-2 pr-4 text-gray-400">#{s.id}</td>
                    <td className="py-2 pr-4 font-medium">{s.filename}</td>
                    <td className="py-2 pr-4">{s.total_rows}</td>
                    <td className="py-2 pr-4">{s.ingested_rows}</td>
                    <td className="py-2 pr-4"><StatusBadge status={s.status} /></td>
                    <td className="py-2 text-gray-400">{new Date(s.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
