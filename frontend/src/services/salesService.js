import { api, get, download } from './api'
export const sales = (params) => get('/sales', params)
export const sale = (id) => get('/sales/' + id)
export const createSale = (input) => api.post('/sales', input)
export const exportSales = (params) => download('/sales/export', 'sales.csv', params)
