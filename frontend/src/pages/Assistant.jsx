import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowUp, Copy, MessageSquare, Pencil, Plus, RotateCcw, Sparkles, Trash2 } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { LineChart } from '../components/charts/Charts'
import { Empty, ErrorState, Field, Heading, Modal, notify, Panel, Result, Submit, Table } from '../components/common/UI'
import { get } from '../services/api'
import { chats, createChat, deleteChat, messages, renameChat, send } from '../services/chatService'

const suggestions = ['Summarize my sales over the past 30 days.', 'Which products need to be restocked?',
  'Forecast revenue for the next 7 days.', 'What are the top-selling products this month?']

function ChatMessage({ row }) {
  const result = row.tool_result
  const graph = result?.chart
  const chartRows = graph?.labels.map((date, index) => ({ date,
    ...Object.fromEntries(graph.datasets.map(({ label, data }) => [label, data[index]])) }))
  return <article className={'message ' + row.role}>
    <div className="message-title">{row.role === 'assistant' ? <><Sparkles size={17} /> Sam's AI</> : 'You'}</div>
    <ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml components={{ img: () => null }}>{row.content}</ReactMarkdown>
    {result?.tools_used?.length > 0 && <div className="tool-list">{result.tools_used.map((tool, index) => <code key={index}>{tool}</code>)}</div>}
    {result?.table?.length > 0 && <Table rows={result.table} />}
    {chartRows && <div className="chat-chart"><strong>{graph.title}</strong><LineChart rows={chartRows} series={graph.datasets.map((item) => item.label)} /></div>}
    {row.role === 'assistant' && <button className="icon-button" aria-label="Copy response"
      onClick={() => notify(() => navigator.clipboard.writeText(row.content), 'Response copied')}><Copy size={15} /></button>}
  </article>
}

export default function Assistant() {
  const cache = useQueryClient()
  const [selected, setSelected] = useState(null)
  const [prompt, setPrompt] = useState('')
  const [editing, setEditing] = useState(null)
  const [busy, setBusy] = useState(false)
  const status = useQuery({ queryKey: ['ai-status'], queryFn: () => get('/system/ai-status') })
  const history = useQuery({ queryKey: ['chats'], queryFn: chats })
  const active = useQuery({ queryKey: ['messages', selected], queryFn: () => messages(selected), enabled: Boolean(selected) })
  const run = useMutation({ mutationFn: send, onSuccess: (data) => {
    setSelected(data.conversation_id)
    setPrompt('')
    cache.invalidateQueries({ queryKey: ['chats'] })
    cache.invalidateQueries({ queryKey: ['messages', data.conversation_id] })
  } })
  const open = (id) => { run.reset(); setSelected(id) }
  async function update(action, after) {
    setBusy(true)
    const result = await notify(action)
    if (result) { after?.(result); cache.invalidateQueries({ queryKey: ['chats'] }) }
    setBusy(false)
  }
  return <><Heading title="AI assistant" description="Ask questions about your store, inventory and trained models." />
    {status.isError && <ErrorState error={status.error} retry={status.refetch} />}
    {status.data && !status.data.configured && <div className="notice"><Sparkles size={18} /> Gemini is not configured. An administrator can enable it in the backend environment.</div>}
    {status.data?.configured && !status.data.business_data_enabled && <div className="notice">Business tools are disabled in the backend environment.</div>}
    <div className="chat-layout">
      <Panel title="Conversations" action={<button title="New chat" aria-label="New chat" className="icon-button" disabled={busy || run.isPending}
        onClick={() => update(() => createChat('New conversation'), (item) => open(item.id))}><Plus size={18} /></button>}>
        <Result query={history}>{(data) => data.length ? <div className="chat-list">{data.map((item) =>
          <div className={selected === item.id ? 'selected' : ''} key={item.id}>
            <button className="chat-select" disabled={run.isPending} onClick={() => open(item.id)}><MessageSquare size={15} />{item.title}</button>
            <button className="icon-button" title="Rename" aria-label="Rename conversation" disabled={busy || run.isPending} onClick={() => setEditing(item)}><Pencil size={14} /></button>
            <button className="icon-button danger" title="Delete" aria-label="Delete conversation" disabled={busy || run.isPending}
              onClick={() => window.confirm('Delete this conversation?') && update(() => deleteChat(item.id), () => {
                if (item.id === selected) open(null)
              })}><Trash2 size={14} /></button>
          </div>)}</div> : <Empty title="No conversations yet" />}</Result>
      </Panel>
      <Panel className="chat-thread">
        <div className="chat-messages">
          {selected && <Result query={active}>{(rows) => rows.map((row) => <ChatMessage row={row} key={row.id} />)}</Result>}
          {(!selected || active.data?.length === 0) && <div className="chat-welcome"><div className="metric-icon emerald"><Sparkles size={22} /></div>
            <h2>How can I help?</h2><div className="suggestions">{suggestions.map((item) => <button className="button" key={item}
              disabled={run.isPending} onClick={() => setPrompt(item)}>{item}</button>)}</div></div>}
          {run.isPending && <div className="waiting" role="status">Analyzing your question…</div>}
          {run.isError && <ErrorState error={run.error} />}
        </div>
        <form className="composer" onSubmit={(event) => {
          event.preventDefault()
          run.mutate({ conversation_id: selected, message: prompt })
        }}>
          <textarea aria-label="Message" value={prompt} maxLength={4000} placeholder="Ask a question about your store…" onChange={(e) => setPrompt(e.target.value)} />
          <button className="button primary" aria-label="Send message" disabled={!status.data?.configured || !prompt.trim() || run.isPending}><ArrowUp size={19} /></button>
        </form>
        {active.data?.at(-1)?.role === 'assistant' && <button className="text-link" disabled={run.isPending || !status.data?.configured}
          onClick={() => run.mutate({ conversation_id: selected, regenerate: true })}><RotateCcw size={15} /> Regenerate response</button>}
      </Panel>
    </div>
    {editing && <Modal title="Rename conversation" close={() => setEditing(null)}><form className="stack" onSubmit={(event) => {
      event.preventDefault()
      const title = new FormData(event.currentTarget).get('title')
      update(() => renameChat(editing.id, title), () => setEditing(null))
    }}><Field title="Title"><input name="title" defaultValue={editing.title} required maxLength={150} /></Field>
      <Submit busy={busy}>Save title</Submit></form></Modal>}
  </>
}
