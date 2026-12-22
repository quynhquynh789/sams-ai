import { api, get } from './api'
export const inventory = (path, params) => get('/inventory' + path, params)
export const adjust = (direction, input) => api.post('/inventory/' + direction, input)
