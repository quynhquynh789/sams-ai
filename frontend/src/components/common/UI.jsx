import { useEffect, useRef } from 'react'
import { AlertCircle, ChevronLeft, ChevronRight, Inbox, LoaderCircle, X } from 'lucide-react'
import { toast } from 'sonner'
import { label } from '../../utils/format'

export function Heading({ title, description, children }) {
  return <header className="page-heading"><div><h1>{title}</h1>{description && <p>{description}</p>}</div>
    {children && <div className="actions">{children}</div>}</header>
}
export function Panel({ title, description, action, children, className = '' }) {
  return <section className={'panel ' + className}>{title && <div className="panel-heading">
    <div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>}{children}</section>
}
export function Empty({ title = 'No records found', children }) {
  return <div className="empty"><Inbox size={24} /><strong>{title}</strong>{children && <p>{children}</p>}</div>
}
export function ErrorState({ error, retry }) {
  return <div className="error-state" role="alert"><AlertCircle size={18} /><span>{error?.message || 'Request failed'}</span>
    {retry && <button className="button smaller" onClick={retry}>Retry</button>}</div>
}
export function Loading() {
  return <div className="skeleton" role="status" aria-label="Loading" />
}
export function Result({ query, children }) {
  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorState error={query.error} retry={query.refetch} />
  return children(query.data)
}
export function Table({ rows = [], columns, action }) {
  if (!rows.length) return <Empty />
  const fields = columns || Object.keys(rows[0]).map((key) => ({ key, title: label(key) }))
  return <div className="table-wrap"><table><thead><tr>{fields.map((field) => <th key={field.key}>{field.title || label(field.key)}</th>)}
    {action && <th>Actions</th>}</tr></thead><tbody>{rows.map((row, index) =>
    <tr key={row.id ?? row.line_id ?? index}>{fields.map((field) => <td key={field.key}>
      {field.render ? field.render(row) : String(row[field.key] ?? '—')}</td>)}{action && <td>{action(row)}</td>}</tr>)}</tbody></table></div>
}
export function Pages({ data, setPage }) {
  const { page, limit, total } = data
  return <footer className="pagination"><span>{total ? Math.min((page - 1) * limit + 1, total) : 0}–{Math.min(page * limit, total)} of {total}</span>
    <div className="actions"><button className="icon-button" aria-label="Previous page" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft size={17} /></button>
    <button className="icon-button" aria-label="Next page" disabled={page * limit >= total} onClick={() => setPage(page + 1)}><ChevronRight size={17} /></button></div></footer>
}
export function Modal({ title, close, children }) {
  const ref = useRef(null)
  useEffect(() => { ref.current?.showModal() }, [])
  return <dialog ref={ref} onCancel={close}><div className="panel-heading"><h2>{title}</h2>
    <button className="icon-button" aria-label="Close" onClick={close}><X size={19} /></button></div>{children}</dialog>
}
export function Field({ title, children }) {
  return <label className="field"><span>{title}</span>{children}</label>
}
export function Submit({ busy, children }) {
  return <button className="button primary" disabled={busy} type="submit">{busy && <LoaderCircle className="spin" size={16} />}{children}</button>
}
export async function notify(operation, success) {
  try {
    const result = await operation()
    if (success) toast.success(success)
    return result
  } catch (error) {
    toast.error(error.message)
    return null
  }
}
