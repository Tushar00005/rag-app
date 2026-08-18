import api from './api'

export async function uploadDocument(file, onUploadProgress) {
  const formData = new FormData()
  formData.append('file', file)

  const { data } = await api.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress,
  })
  return data
}

export async function listDocuments() {
  const { data } = await api.get('/documents')
  return data
}

export async function getDocument(documentId) {
  const { data } = await api.get(`/documents/${documentId}`)
  return data
}

export async function deleteDocument(documentId) {
  const { data } = await api.delete(`/documents/${documentId}`)
  return data
}

export async function getDashboardStats() {
  const { data } = await api.get('/dashboard/stats')
  return data
}
