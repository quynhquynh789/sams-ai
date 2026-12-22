import { api, get } from './api'
export const categories = () => get('/categories')
export const saveCategory = (input, id) => id ? api.put('/categories/' + id, input) : api.post('/categories', input)
export const deleteCategory = (id) => api.delete('/categories/' + id)
