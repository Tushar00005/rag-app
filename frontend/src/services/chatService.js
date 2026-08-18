import api from './api'

export async function listConversations() {
  const { data } = await api.get('/conversations')
  return data
}

export async function createConversation(title) {
  const { data } = await api.post('/conversations', { title })
  return data
}

export async function getConversation(conversationId) {
  const { data } = await api.get(`/conversations/${conversationId}`)
  return data
}

export async function sendMessage(conversationId, content) {
  const { data } = await api.post(`/conversations/${conversationId}/messages`, { content })
  return data
}

export async function deleteConversation(conversationId) {
  const { data } = await api.delete(`/conversations/${conversationId}`)
  return data
}
