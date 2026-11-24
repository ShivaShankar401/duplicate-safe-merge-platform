import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import DashboardPage from './pages/DashboardPage.jsx'
import UploadPage from './pages/UploadPage.jsx'
import RecordsPage from './pages/RecordsPage.jsx'
import DuplicatesPage from './pages/DuplicatesPage.jsx'
import ReportsPage from './pages/ReportsPage.jsx'
import LineagePage from './pages/LineagePage.jsx'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/upload" element={<UploadPage />} />
        <Route path="/records" element={<RecordsPage />} />
        <Route path="/duplicates" element={<DuplicatesPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/lineage" element={<LineagePage />} />
      </Routes>
    </Layout>
  )
}
