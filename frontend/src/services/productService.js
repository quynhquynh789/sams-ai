import { api, get } from './api'
export const products = (params) => get('/products', params)
export const saveProduct = (input, id) => id ? api.put('/products/' + id, input) : api.post('/products', input)
export const archiveProduct = (id) => api.delete('/products/' + id)
