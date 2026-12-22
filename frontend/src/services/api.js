import axios from 'axios'
import { useSession } from '../stores/session'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1',
  timeout: 60000,
})

api.interceptors.request.use((config) => {
  const token = useSession.getState().token
  if (token) config.headers.Authorization = 'Bearer ' + token
  return config
})

api.interceptors.response.use(
  (response) => response.config.responseType === 'blob' ? response.data : response.data.data,
  (error) => {
    if (error.response?.status === 401 && error.config?.url !== '/auth/login') {
      useSession.getState().setToken(null)
    }
    const details = error.response?.data?.error
    error.message = details?.details?.length
      ? details.message + ' — ' + details.details.map(({ field }) => field).join(', ')
      : details?.message || error.message
    return Promise.reject(error)
  },
)

export const get = (path, params) => api.get(path, { params })
export async function download(path, filename, params) {
  const blob = await api.get(path, { params, responseType: 'blob' })
  saveFile(blob, filename)
}
export function saveFile(blob, filename) {
  const url = URL.createObjectURL(blob)
  const anchor = Object.assign(document.createElement('a'), { href: url, download: filename })
  anchor.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
