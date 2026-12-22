import { CalendarDays } from 'lucide-react'
import { dateRange } from '../../utils/format'

export function Range({ range, setRange, preset, setPreset }) {
  return <div className="range"><div className="select-wrap"><CalendarDays size={15} /><select aria-label="Date range" value={preset}
    onChange={(event) => { const value = event.target.value; setPreset(value); if (value !== 'custom') setRange(dateRange(+value)) }}>
    <option value="1">Today</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option>
    <option value="365">Last 12 months</option><option value="custom">Custom range</option>
  </select></div>{preset === 'custom' && <>
    <input aria-label="Start date" type="date" value={range.start} max={range.end} onChange={(e) => setRange({ ...range, start: e.target.value })} />
    <input aria-label="End date" type="date" value={range.end} min={range.start} onChange={(e) => setRange({ ...range, end: e.target.value })} />
  </>}</div>
}
