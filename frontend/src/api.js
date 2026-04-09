import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const taskApi = {
  list: (params) => api.get('/tasks', { params }),
  get: (id) => api.get(`/tasks/${id}`),
  create: (data) => api.post('/tasks', data),
  update: (id, data) => api.put(`/tasks/${id}`, data),
  delete: (id) => api.delete(`/tasks/${id}`),
  batchCreate: (data) => api.post('/tasks/batch', data),
}

export const todoApi = {
  create: (taskId, data) => api.post(`/tasks/${taskId}/todos`, data),
  update: (id, data) => api.put(`/todos/${id}`, data),
  delete: (id) => api.delete(`/todos/${id}`),
  reorder: (taskId, orders) => api.put(`/tasks/${taskId}/todos/order`, { orders }),
}

export const logApi = {
  getByTask: (taskId) => api.get(`/tasks/${taskId}/logs`),
  getAll: (params) => api.get('/logs', { params }),
  addNote: (taskId, content) => api.post(`/tasks/${taskId}/logs`, { content, type: 'manual_note' }),
}

export const reminderApi = {
  create: (taskId, data) => api.post(`/tasks/${taskId}/reminders`, data),
  list: () => api.get('/reminders'),
  delete: (id) => api.delete(`/reminders/${id}`),
}

export const claudeApi = {
  sessions: () => api.get('/claude/sessions'),
  session: (id) => api.get(`/claude/sessions/${id}`),
  detectEditor: (projectDir) => api.post('/claude/detect-editor', { project_dir: projectDir }),
  openEditor: (projectDir, editor = 'auto') => api.post('/claude/open-vscode', { project_dir: projectDir, editor }),
  openVSCode: (projectDir) => api.post('/claude/open-vscode', { project_dir: projectDir, editor: 'auto' }),
  focusTerminal: (sessionId) => api.post('/claude/focus-terminal', { session_id: sessionId }),
  scanDir: (directory) => api.post('/claude/scan-dir', { directory }),
  listTodos: (sessionId) => api.get(`/claude/sessions/${sessionId}/todos`),
  createTodo: (sessionId, content) => api.post(`/claude/sessions/${sessionId}/todos`, { content }),
  updateTodo: (todoId, data) => api.put(`/claude/session-todos/${todoId}`, data),
  deleteTodo: (todoId) => api.delete(`/claude/session-todos/${todoId}`),
}
