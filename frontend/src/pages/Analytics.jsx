import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Bars, LineChart } from '../components/charts/Charts'
import { Range } from '../components/common/Range'
import { Heading, Panel, Result, Table } from '../components/common/UI'
import { analytics } from '../services/analyticsService'
import { dateRange, money, number } from '../utils/format'

export default function Analytics() {
  const [preset, setPreset] = useState('30')
  const [range, setRange] = useState(() => dateRange(30))
  const [group, setGroup] = useState('daily')
  const query = useQuery({ queryKey: ['analytics', range, group], queryFn: async () => {
    const [trend, comparison, categories, top] = await Promise.all([
      analytics('revenue', { ...range, group }), analytics('comparison', range),
      analytics('categories', range), analytics('top-products', range),
    ])
    return { trend, comparison, categories, top }
  } })
  return <><Heading title="Sales analytics" description="Explore revenue, gross profit and category performance.">
    <Range {...{ range, setRange, preset, setPreset }} />
  </Heading><Result query={query}>{({ trend, comparison, categories, top }) => <>
    <div className="metric-grid three">
      <Panel title="Current revenue"><strong className="value">{money(comparison.revenue)}</strong></Panel>
      <Panel title="Previous period"><strong className="value">{money(comparison.previous_revenue)}</strong></Panel>
      <Panel title="Sales growth"><strong className="value">{comparison.growth == null ? '—' : number(comparison.growth) + '%'}</strong></Panel>
    </div>
    <Panel title="Revenue and profit" action={<select aria-label="Group by" value={group} onChange={(e) => setGroup(e.target.value)}>
      <option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option>
    </select>}><LineChart rows={trend} series={['revenue', 'profit']} height={310} /></Panel>
    <div className="split"><Panel title="Top products"><Table rows={top} columns={[
      { key: 'name', title: 'Product' }, { key: 'quantity', title: 'Units' },
      { key: 'revenue', render: (row) => money(row.revenue) }, { key: 'profit', render: (row) => money(row.profit) },
    ]} /></Panel><Panel title="Category performance"><Bars rows={categories} height={320} /></Panel></div>
  </>}</Result></>
}
