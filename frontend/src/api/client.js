import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const PREFIX = `${API_BASE}/api/v1`

const api = axios.create({ baseURL: PREFIX })

export const getHealth = () => api.get('/health')
export const getDashboardStats = () => api.get('/dashboard/stats')
export const uploadCSV = (file) => {
  const form = new FormData()
  form.append('file', file)
  return api.post('/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
export const listUploads = () => api.get('/uploads')
export const listRecords = (params) => api.get('/records', { params })
export const runDetection = () => api.post('/duplicates/detect')
export const listDuplicates = (params) => api.get('/duplicates', { params })
export const previewRepair = (groupId) => api.get(`/duplicates/${groupId}/preview`)
export const repairDuplicates = (group_ids) => api.post('/duplicates/repair', { group_ids })
export const repairAll = () => api.post('/duplicates/repair/all')
export const getSummaryReport = () => api.get('/reports/summary')
export const getLineage = (params) => api.get('/reports/lineage', { params })
export const exportRecordsCSV = (status) => {
  const url = `${PREFIX}/reports/export/records${status ? `?status=${status}` : ''}`
  window.open(url, '_blank')
}

export default api
