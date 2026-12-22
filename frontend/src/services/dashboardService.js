import { get } from './api'
export async function dashboard(range) {
  const [summary, daily, monthly, categories, top, recent, restock] = await Promise.all([
    get('/dashboard/summary', range), get('/dashboard/revenue-chart', range),
    get('/dashboard/revenue-chart', { ...range, group: 'monthly' }),
    get('/dashboard/category-sales', range), get('/dashboard/top-products', range),
    get('/dashboard/recent-transactions', range), get('/dashboard/recommendations'),
  ])
  return { summary, daily, monthly, categories, top, recent, restock }
}
