export const money = (value) => new Intl.NumberFormat('en-VN', { style: 'currency', currency: 'VND' }).format(value ?? 0)
export const number = (value) => new Intl.NumberFormat('en', { maximumFractionDigits: 3 }).format(value ?? 0)
export const compact = (value) => new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 }).format(value)
export const label = (text) => String(text).replaceAll('_', ' ').replace(/^./, (letter) => letter.toUpperCase())
export function dateRange(days, now = new Date()) {
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Ho_Chi_Minh', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now)
  const start = new Date(today + 'T00:00:00Z')
  start.setUTCDate(start.getUTCDate() - days + 1)
  return { start: start.toISOString().slice(0, 10), end: today }
}
export function csvCell(value) {
  const string = String(value ?? '')
  return '"' + string.replaceAll('"', '""') + '"'
}
