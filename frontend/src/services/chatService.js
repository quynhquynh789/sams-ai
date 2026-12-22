import { api, get } from './api'
const root = '/chat/conversations'
export const chats = () => get(root)
export const messages = (id) => get(root + '/' + id + '/messages')
export const createChat = (title) => api.post(root, { title })
export const renameChat = (id, title) => api.patch(root + '/' + id, { title })
export const deleteChat = (id) => api.delete(root + '/' + id)
export const send = (input) => api.post('/chat', input)
