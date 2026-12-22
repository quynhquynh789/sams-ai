import { api, get, download } from './api'
export const preview = () => get('/datasets/preview')
export const overview = () => get('/datasets')
export const datasetAction = (action, body) => api.post('/datasets/' + action, body)
export const exportDataset = () => download('/datasets/download', 'transactions.csv')
