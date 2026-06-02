import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

// 响应拦截
api.interceptors.response.use(
  (res) => res,
  (err) => {
    console.error('API Error:', err.response?.data || err.message)
    return Promise.reject(err)
  }
)

export const chatApi = {
  sendMessage(data: { message: string; session_id?: string; knowledge_base_id?: number }) {
    return api.post('/chat', data)
  },
  getConversations(limit = 20) {
    return api.get('/chat/conversations', { params: { limit } })
  },
  getMessages(sessionId: string, limit = 50) {
    return api.get(`/chat/conversations/${sessionId}/messages`, { params: { limit } })
  },
  deleteConversation(sessionId: string) {
    return api.delete(`/chat/conversations/${sessionId}`)
  },
}

export const knowledgeApi = {
  getBases() {
    return api.get('/knowledge/bases')
  },
  getBase(id: number) {
    return api.get(`/knowledge/bases/${id}`)
  },
  createBase(data: any) {
    return api.post('/knowledge/bases', data)
  },
  updateBase(id: number, data: any) {
    return api.put(`/knowledge/bases/${id}`, data)
  },
  deleteBase(id: number) {
    return api.delete(`/knowledge/bases/${id}`)
  },
  getDocuments(kbId: number, status?: string) {
    return api.get(`/knowledge/bases/${kbId}/documents`, { params: { status } })
  },
  uploadDocuments(kbId: number, files: File[]) {
    const form = new FormData()
    files.forEach(f => form.append('files', f))
    return api.post(`/knowledge/bases/${kbId}/documents/upload`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  deleteDocument(kbId: number, docId: number) {
    return api.delete(`/knowledge/bases/${kbId}/documents/${docId}`)
  },
}
