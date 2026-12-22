import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { ArrowDownRight, ArrowUpRight, Boxes, CircleDollarSign, PackageMinus, Receipt, ShoppingBasket, Sparkles, TrendingUp, Wallet } from 'lucide-react'
import { Bars, LineChart } from '../components/charts/Charts'
import { Range } from '../components/common/Range'
import { Heading, Panel, Result, Table, Empty } from '../components/common/UI'
import { dashboard } from '../services/dashboardService'
import { dateRange, money, number } from '../utils/format'

const indicators = [
  ['revenue', 'Total revenue', Wallet, money, 'emerald'],
  ['profit', 'Gross profit', CircleDollarSign, money, 'blue'],
  ['orders', 'Total orders', ShoppingBasket, number, 'purple'],
  ['average_order_value', 'Average order value', Receipt, money, 'gold'],
  ['products', 'Active products', Boxes, number, 'blue'],
  ['low_stock', 'Low-stock products', PackageMinus, number, 'gold'],
]

export default function Dashboard() {
  const [preset, setPreset] = useState('30')
  const [range, setRange] = useState(() => dateRange(30))
  const [group, setGroup] = useState('daily')
  const query = useQuery({ queryKey: ['dashboard', range], queryFn: () => dashboard(range) })
  return <>
    <Heading title="Store overview" description="Sales, inventory and performance across your retail store and café.">
      <Range {...{ range, setRange, preset, setPreset }} />
    </Heading>
    <Result query={query}>{({ summary, daily, monthly, categories, top, recent, restock }) => <>
      <div className="metric-grid">{indicators.map(([key, title, Icon, format, color]) =>
        <div className="metric panel" key={key}><div className={'metric-icon ' + color}><Icon size={18} /></div>
          <span>{title}</span><strong>{format(summary[key])}</strong>
          {key === 'revenue' && summary.growth !== null && <small className={summary.growth >= 0 ? 'positive' : 'negative'}>
            {summary.growth >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
            {number(summary.growth)}% vs. previous period</small>}
        </div>)}</div>
      <div className="split">
        <Panel title="Revenue trend" description="Net sales in VND" action={<div className="segments">
          {['daily', 'monthly'].map((item) => <button key={item} className={group === item ? 'selected' : ''} onClick={() => setGroup(item)}>{item}</button>)}
        </div>}><LineChart rows={group === 'daily' ? daily : monthly} /></Panel>
        <Panel title="Category performance" description="Top categories by revenue"><Bars rows={categories.slice(0, 7)} /></Panel>
      </div>
      <div className="split">
        <Panel title="Recent transactions" action={<Link className="text-link" to="/sales">View sales <ArrowUpRight size={14} /></Link>}><Table rows={recent} columns={[
          { key: 'transaction_code', title: 'Reference', render: (row) => <span className="mono">{row.transaction_code.slice(0, 20)}</span> },
          { key: 'transaction_date', title: 'Date' }, { key: 'total_amount', title: 'Revenue', render: (row) => money(row.total_amount) },
          { key: 'total_profit', title: 'Profit', render: (row) => money(row.total_profit) },
        ]} /></Panel>
        <Panel title="Restock recommendations" description={restock.version ? 'Prioritized by predicted product movement' : 'Based on current stock and minimum levels'} action={<Sparkles size={18} className="positive" />}>
          {restock.items.length ? <ul className="recommendations">{restock.items.map((item) => <li key={item.id}><div><strong>{item.name}</strong>
            <small>{item.stock_quantity} in stock · minimum {item.minimum_stock}</small>
            {item.prediction && <small>{item.prediction} · {number(item.probability * 100)}%</small>}</div>
            <span className="badge">+{item.recommended_quantity}</span></li>)}</ul> :
            <Empty title="Stock levels look good" />}
          <Link to="/assistant" className="text-link"><Sparkles size={14} /> Ask AI about performance</Link>
        </Panel>
      </div>
      <Panel title="Top-selling products" action={<TrendingUp size={18} className="positive" />}><Table rows={top} columns={[
        { key: 'name', title: 'Product' }, { key: 'quantity', title: 'Units sold' },
        { key: 'revenue', render: (row) => money(row.revenue) }, { key: 'profit', render: (row) => money(row.profit) },
      ]} /></Panel>
    </>}</Result>
  </>
}
