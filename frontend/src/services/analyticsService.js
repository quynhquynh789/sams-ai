import { get } from './api'
export const analytics = (path, params) => get('/analytics/' + path, params)
