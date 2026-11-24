import { useState, useEffect } from 'react'
import { getDashboardStats, getHealth } from '../api/client'
import StatCard from '../components/ui/StatCard.jsx'
import LoadingSpinner from '../components/ui/LoadingSpinner.jsx'
import {
  Database, AlertTriangle, CheckCircle, Wrench,
  Upload, Layers, Activity, RefreshCw,
} from 'lucide-react'

export default function DashboardPage() {
  const [stats, setStats] = useState(null)
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = async () => {
    setLoading(true)
    setError(null)
    try {
      const [sRes, hRes] = await Promise.all([getDashboardStats(), getHealth()])
      setStats(sRes.data)
      setHealth(hRes.data)
    } catch (err) {
      setError(err.message || 'Failed to load dashboard. Is the backend running?')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [])

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">
            Duplicate-Safe Incremental Merge Diagnostics &amp; Repair Platform
          </p>
        </div>
        <button onClick={fetchData} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {/* API Health Banner */}
      {health && (
        <div className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium border ${
          health.status === 'ok'
            ? 'bg-green-50 border-green-200 text-green-800'
            : 'bg-yellow-50 border-yellow-200 text-yellow-800'
        }`}>
          <Activity className="w-4 h-4" />
          <span>API: {health.status.toUpperCase()}</span>
          <span>·</span>
          <span>Database: {health.database_type || 'PostgreSQL'} ({health.database_name || 'duplicate_safe_merge'})</span>
          <span>·</span>
          <span>Status: {health.database}</span>
          <span>·</span>
          <span>v{health.version}</span>
        </div>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          ⚠️ {error}
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading statistics…" />
      ) : stats ? (
        <>
          {/* Stat cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              label="Total Records"
              value={stats.total_records}
              icon={Database}
              variant="blue"
              sub="All ingested records"
            />
            <StatCard
              label="Duplicate Groups"
              value={stats.duplicate_groups}
              icon={Layers}
              variant="yellow"
              sub="Shared order_id clusters"
            />
            <StatCard
              label="Duplicate Records"
              value={stats.duplicate_records}
              icon={AlertTriangle}
              variant="red"
              sub="Non-survivor duplicates"
            />
            <StatCard
              label="Repaired Records"
              value={stats.repaired_records}
              icon={CheckCircle}
              variant="green"
              sub="Safely merged survivors"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <StatCard
              label="Active Records"
              value={stats.active_records}
              icon={Database}
              variant="blue"
              sub="Clean, deduplicated"
            />
            <StatCard
              label="Pending Repair"
              value={stats.pending_repair}
              icon={Wrench}
              variant="purple"
              sub="Groups awaiting repair"
            />
            <StatCard
              label="Upload Sessions"
              value={stats.upload_sessions}
              icon={Upload}
              variant="gray"
              sub="CSV files ingested"
            />
          </div>

          {/* Quick actions */}
          <div className="card">
            <h2 className="text-lg font-semibold mb-4">Quick Actions</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <a href="/upload" className="btn-primary text-center text-sm">📁 Upload CSV</a>
              <a href="/duplicates" className="btn-secondary text-center text-sm">🔍 Detect &amp; Repair</a>
              <a href="/reports" className="btn-secondary text-center text-sm">📊 View Reports</a>
            </div>
          </div>

          <p className="text-xs text-gray-400 text-right">
            Last updated: {new Date(stats.last_updated).toLocaleString()}
          </p>
        </>
      ) : null}
    </div>
  )
}
