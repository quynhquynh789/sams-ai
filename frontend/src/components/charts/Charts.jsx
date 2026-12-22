import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { compact, label, money } from '../../utils/format'
import { Empty } from '../common/UI'

const colors = ['#139675', '#a0ceb6', '#d79046']
const axis = { fontSize: 11, fill: '#6b8078' }

export function LineChart({ rows, series = ['revenue'], height = 260 }) {
  const chartId = useId()
  if (!rows?.length) return <Empty title="No chart data" />
  return <ResponsiveContainer width="100%" height={height} initialDimension={{ width: 520, height }}>
    <AreaChart data={rows} margin={{ top: 12, right: 12, left: -12, bottom: 2 }}>
      <defs>{series.map((key, index) => <linearGradient id={chartId + key} key={key} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={colors[index]} stopOpacity={0.22} /><stop offset="100%" stopColor={colors[index]} stopOpacity={0.015} />
      </linearGradient>)}</defs>
      <CartesianGrid stroke="var(--border)" strokeDasharray="4 4" vertical={false} />
      <XAxis dataKey="date" tick={axis} tickLine={false} axisLine={false} minTickGap={36} tickFormatter={(value) => value.length > 7 ? value.slice(5) : value} />
      <YAxis tick={axis} tickFormatter={compact} axisLine={false} tickLine={false} width={55} />
      <Tooltip formatter={(value, key) => [money(value), label(key)]} contentStyle={{ background: 'var(--surface)', borderColor: 'var(--border)', borderRadius: 12 }} />
      {series.map((key, index) => <Area key={key} dataKey={key} type="monotone" stroke={colors[index]} strokeWidth={2.5} fill={'url(#' + chartId + key + ')'} dot={false} />)}
    </AreaChart>
  </ResponsiveContainer>
}

export function Bars({ rows, value = 'revenue', height = 260, format = money }) {
  if (!rows?.length) return <Empty title="No chart data" />
  return <ResponsiveContainer width="100%" height={height} initialDimension={{ width: 350, height }}>
    <BarChart data={rows} layout="vertical" margin={{ left: 4, right: 8 }}>
      <XAxis type="number" hide /><YAxis type="category" dataKey="name" width={110} tick={axis} axisLine={false} tickLine={false} />
      <Tooltip formatter={(amount) => format(amount)} cursor={{ fill: 'var(--soft)' }}
        contentStyle={{ background: 'var(--surface)', borderColor: 'var(--border)', borderRadius: 12 }} />
      <Bar dataKey={value} fill="#169474" radius={[0, 5, 5, 0]} maxBarSize={14} />
    </BarChart>
  </ResponsiveContainer>
}
import { useId } from 'react'
