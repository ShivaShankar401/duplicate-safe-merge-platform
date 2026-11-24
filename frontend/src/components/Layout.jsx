import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Upload, Database, AlertTriangle,
  BarChart3, GitBranch, Layers,
} from 'lucide-react'
import clsx from 'clsx'

const NAV = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/upload', icon: Upload, label: 'Upload CSV' },
  { to: '/records', icon: Database, label: 'Records' },
  { to: '/duplicates', icon: AlertTriangle, label: 'Duplicates' },
  { to: '/reports', icon: BarChart3, label: 'Reports' },
  { to: '/lineage', icon: GitBranch, label: 'Lineage' },
]

export default function Layout({ children }) {
  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-64 bg-gray-900 text-white flex flex-col fixed inset-y-0 left-0 z-40">
        {/* Logo */}
        <div className="flex items-center gap-3 px-6 py-5 border-b border-gray-700">
          <Layers className="text-blue-400 w-7 h-7 shrink-0" />
          <div>
            <div className="font-bold text-sm leading-tight">Duplicate-Safe</div>
            <div className="text-xs text-gray-400 leading-tight">Merge Platform</div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-blue-600 text-white'
                    : 'text-gray-300 hover:bg-gray-800 hover:text-white',
                )
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="px-4 py-3 border-t border-gray-700 text-xs text-gray-500">
          v1.0.0 · Phase 1
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 ml-64 flex flex-col min-h-screen">
        <main className="flex-1 p-6 max-w-7xl mx-auto w-full">
          {children}
        </main>
      </div>
    </div>
  )
}
