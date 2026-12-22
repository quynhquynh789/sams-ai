import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'sonner'
import '@fontsource/inter/400.css'
import '@fontsource/inter/500.css'
import '@fontsource/inter/600.css'
import '@fontsource/inter/700.css'
import './style.css'
import App from './App'

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: (count, error) => (error.response?.status || 500) >= 500 && count < 1, staleTime: 20000 } },
})
createRoot(document.getElementById('root')).render(<QueryClientProvider client={queryClient}>
  <BrowserRouter><App /></BrowserRouter><Toaster position="bottom-right" richColors />
</QueryClientProvider>)
