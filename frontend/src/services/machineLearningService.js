import { api, get, download } from './api'
export const models = () => get('/ml/models')
export const metrics = (kind) => get('/ml/metrics/' + kind)
export const train = (kind, trees) => api.post('/ml/train/' + kind, { trees })
export const job = (id) => get('/ml/training-jobs/' + id)
export const predict = (kind, payload) => api.post('/ml/predict/' + kind, payload)
export const artifact = (name, kind) => download('/ml/charts/' + name, name, { kind })
