import { create } from 'zustand'

export const useSession = create((set) => ({
  token: sessionStorage.getItem('sams-token'),
  theme: localStorage.getItem('sams-theme') || 'light',
  setToken(token) {
    if (token) sessionStorage.setItem('sams-token', token)
    else sessionStorage.removeItem('sams-token')
    set({ token })
  },
  toggleTheme() {
    set(({ theme }) => {
      const next = theme === 'dark' ? 'light' : 'dark'
      localStorage.setItem('sams-theme', next)
      return { theme: next }
    })
  },
}))
