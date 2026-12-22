import { api, get } from './api'
export const login = (input) => api.post('/auth/login', input)
export const profile = () => get('/auth/me')
export const logout = () => api.post('/auth/logout')
export const changePassword = (input) => api.post('/auth/change-password', input)
