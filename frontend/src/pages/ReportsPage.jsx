import { useState, useEffect } from 'react'
import { getSummaryReport, exportRecordsCSV } from '../api/client'
import LoadingSpinner from '../components/ui/LoadingSpinner.jsx'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts'
import { Download } from 'lucide-react'

const PIE_COLORS = ['#3b82f6','#f59e0b','#ef4444','#10b981','#8b5cf6','#ec4899']

export default function ReportsPage() {
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getSummaryReport().then(r => setReport(r.data)).finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />
  if (!report) return <p className="text-gray-500">No data</p>

  const { record_counts, classification_breakdown, region_breakdown, category_breakdown } = report

  const statusData = [
    { name: 'Active', value: record_counts.active },
    { name: 'Duplicate', value: record_counts.duplicate },
    { name: 'Repaired', value: record_counts.repaired },
    { name: 'Archived', value: record_counts.archived },
  ].filter(d => d.value > 0)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Reports</h1>
          <p className="text-sm text-gray-500 mt-1">Analytics and CSV export</p>
        </div>
        <button onClick={() => exportRecordsCSV()} className="btn-secondary flex items-center gap-2 text-sm">
          <Download className="w-4 h-4" /> Export All Records
        </button>
      </div>

      {/* Summary boxes */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: 'Total', value: record_counts.total, color: 'blue' },
          { label: 'Active', value: record_counts.active, color: 'green' },
          { label: 'Duplicate', value: record_counts.duplicate, color: 'red' },
          { label: 'Repaired', value: record_counts.repaired, color: 'purple' },
          { label: 'Archived', value: record_counts.archived, color: 'gray' },
        ].map(({ label, value, color }) => (
          <div key={label} className={`card text-center border-t-4 border-${color}-400`}>
            <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
            <p className="text-2xl font-bold mt-1">{value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Status Pie */}
        <div className="card">
          <h2 className="text-base font-semibold mb-4">Record Status Distribution</h2>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={statusData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label={({ name, percent }) => `${name} ${(percent*100).toFixed(0)}%`}>
                {statusData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Classification Bar */}
        <div className="card">
          <h2 className="text-base font-semibold mb-4">Duplicate Classification Breakdown</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={classification_breakdown} layout="vertical" margin={{ left: 10 }}>
              <XAxis type="number" />
              <YAxis dataKey="classification" type="category" width={130} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#3b82f6" radius={[0,4,4,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Region Bar */}
        <div className="card">
          <h2 className="text-base font-semibold mb-4">Active Records by Region</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={region_breakdown}>
              <XAxis dataKey="region" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#10b981" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Category Bar */}
        <div className="card">
          <h2 className="text-base font-semibold mb-4">Active Records by Category</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={category_breakdown}>
              <XAxis dataKey="category" tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#8b5cf6" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
